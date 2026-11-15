"""Measure the current API-free CLI on the part 02 development fixture."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from statistics import median
from time import perf_counter
from zoneinfo import ZoneInfo

from baseline_cases import CASES, BaselineCase
from data_source import DataSource
from logic import ChatLab
from parse import parse_message
from storage import FAQStore


LAB = Path(__file__).resolve().parent
DATA = LAB.parent / "data_v4"
FAQ_DB = LAB / "state" / "faq.sqlite3"
REPORT = LAB / "BASELINE_REPORT.md"
PROFILE_MARKERS = re.compile(
    r"tôi|lương|ngân sách|trả trước|trả góp|km/ngày|tuổi|\b\d{9,11}\b|@",
    re.IGNORECASE,
)


class SimulatedJev:
    def __init__(self):
        self.calls = 0

    def decide(self, message, context, candidates):
        self.calls += 1
        return {"decision": {"selected_key": None, "relevance": "uncertain",
                             "confidence": 0.2, "reason": "simulated"},
                "trace": {"fixture": True}}


class SimulatedWriter:
    def __init__(self):
        self.calls = 0

    def interpret(self, message, context, slots):
        self.calls += 1
        return {"message_type": "question", "intents": [],
                "needs_clarification": True, "multi_intent": False, "usage": {}}

    def compose(self, question, evidence):
        raise AssertionError("No composition is expected for an unresolved simulated decision")


def inspect_faq_read_only(path: Path = FAQ_DB) -> dict:
    """Open the pre-existing FAQ without invoking FAQStore (which writes on init)."""
    if not path.is_file():
        return {"exists": False, "rows": 0, "profile_like_keys": []}
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        connection.execute("PRAGMA query_only=ON")
        rows = connection.execute(
            "SELECT canonical_key, canonical_question, parameterized, status FROM faq"
        ).fetchall()
    finally:
        connection.close()
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError("FAQ SQLite changed during read-only inventory")
    return {"exists": True, "rows": len(rows), "sha256": before,
            "status_counts": dict(Counter(row[3] for row in rows)),
            "parameterized_rows": sum(bool(row[2]) for row in rows),
            "parameterized_keys": [row[0][:12] for row in rows if row[2]],
            "profile_like_keys": [row[0][:12] for row in rows
                                  if PROFILE_MARKERS.search(row[1] or "")],
            "hash_unchanged": True}


def observe_case(case: BaselineCase, data: DataSource) -> dict:
    if case.split != "development":
        raise ValueError("Holdout must not be run during baseline development")
    if case.mode not in {"offline", "simulated_jev"}:
        raise ValueError("Baseline must not call live APIs")
    store = FAQStore(":memory:")
    jev = SimulatedJev() if case.mode == "simulated_jev" else None
    writer = SimulatedWriter() if jev else None
    chat = ChatLab(data, store, "live" if jev else "offline", jev, writer)
    turns = []
    try:
        for question in case.turns:
            parsed = parse_message(question, data, chat.current_vehicles)
            started = perf_counter()
            result = chat.answer(question)
            latency_ms = round((perf_counter() - started) * 1000, 3)
            turns.append({"question": question, "answer": result.get("answer", ""),
                          "route": result.get("route"),
                          "statuses": [unit.get("status") for unit in result.get("units", [])],
                          "intents": list(result.get("decision", {}).get("intents", [])),
                          "source_ids": [source.get("source_id")
                                         for source in result.get("citations", [])],
                          "slots": {name: parsed.get(name) for name in
                                    ("budget_vnd", "monthly_income_vnd", "daily_km",
                                     "price_type", "price_context", "charge_type",
                                     "vehicles", "negated_feature")},
                          "latency_ms": latency_ms})
        item_count = store.stats()["items"]
    finally:
        store.close()
    observed = {"case_id": case.case_id, "mode": case.mode, "turns": turns,
                "faq_items": item_count, "faq_storage": ":memory:",
                "real_api_calls": 0, "simulated_jev_calls": jev.calls if jev else 0,
                "simulated_writer_calls": writer.calls if writer else 0}
    observed["check_failures"] = assess_case(case, observed)
    return observed


def assess_case(case: BaselineCase, observed: dict) -> list[str]:
    """Evaluate only explicit observable checks, not broad semantic correctness."""
    checks = case.checks
    turns = observed["turns"]
    last = turns[-1]
    failures = []

    def require(label: str, condition: bool, actual: object):
        if not condition:
            failures.append(f"{label}: observed {actual!r}")

    if "last_route_in" in checks:
        require("last_route_in", last["route"] in checks["last_route_in"], last["route"])
    if "last_route_not_in" in checks:
        require("last_route_not_in", last["route"] not in checks["last_route_not_in"], last["route"])
    if "last_status_in" in checks:
        require("last_status_in", bool(last["statuses"]) and all(
            status in checks["last_status_in"] for status in last["statuses"]), last["statuses"])
    if "last_min_sources" in checks:
        require("last_min_sources", len(last["source_ids"]) >= checks["last_min_sources"],
                last["source_ids"])
    if "last_sources_exact" in checks:
        require("last_sources_exact", len(last["source_ids"]) == checks["last_sources_exact"],
                last["source_ids"])
    if "last_unit_count_at_least" in checks:
        require("last_unit_count_at_least",
                len(last["statuses"]) >= checks["last_unit_count_at_least"],
                last["statuses"])
    for text in checks.get("last_answer_contains", ()):
        require(f"last_answer_contains {text}", text.casefold() in last["answer"].casefold(),
                last["answer"])
    for text in checks.get("last_answer_excludes", ()):
        require(f"last_answer_excludes {text}", text.casefold() not in last["answer"].casefold(),
                last["answer"])
    for intent in checks.get("last_intents_exclude", ()):
        require(f"last_intents_exclude {intent}", intent not in last["intents"], last["intents"])
    for route in checks.get("all_routes_exclude", ()):
        actual = [turn["route"] for turn in turns]
        require(f"all_routes_exclude {route}", route not in actual, actual)
    for text in checks.get("all_answers_exclude", ()):
        matching_turns = [index for index, turn in enumerate(turns, 1)
                          if text.casefold() in turn["answer"].casefold()]
        require(f"all_answers_exclude {text}",
                not matching_turns, f"matching turns {matching_turns}")
    for key in ("last_budget_vnd", "last_monthly_income_vnd"):
        if key in checks:
            slot = key.removeprefix("last_")
            require(key, last["slots"].get(slot) == checks[key], last["slots"].get(slot))
    if "first_budget_vnd" in checks:
        require("first_budget_vnd", turns[0]["slots"]["budget_vnd"] == checks["first_budget_vnd"],
                turns[0]["slots"]["budget_vnd"])
    if "turn_budgets" in checks:
        actual = tuple(turn["slots"]["budget_vnd"] for turn in turns)
        require("turn_budgets", actual == checks["turn_budgets"], actual)
    if "faq_items_at_most" in checks:
        require("faq_items_at_most", observed["faq_items"] <= checks["faq_items_at_most"],
                observed["faq_items"])
    return failures


def run_development(data: DataSource) -> list[dict]:
    return [observe_case(case, data) for case in CASES if case.split == "development"]


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def render_report(observed: list[dict], *, inventory: dict, data: DataSource,
                  generated_at: str) -> str:
    by_id = {case.case_id: case for case in CASES}
    passed = sum(not item["check_failures"] for item in observed)
    failed = len(observed) - passed
    latencies = [turn["latency_ms"] for item in observed for turn in item["turns"]]
    lines = ["# Đo offline `chat_cli_lab` tại thời điểm chạy", "",
             f"**Thời điểm đo (Asia/Bangkok):** {generated_at}  ",
             f"**Data v4 fingerprint:** `{data.fingerprint}` ({len(data.vehicles)} xe)  ",
             "**Chế độ:** offline, trừ ca Jev được ghi rõ là provider giả lập; "
             "mọi ca dùng FAQ `:memory:` và không gọi API thật.  ",
             f"**Ca phát triển đã chạy:** {len(observed)}; kiểm tra quan sát đạt {passed}, "
             f"chưa đạt {failed}. Đây là kiểm tra proxy có ghi trong fixture, "
             "không phải tỷ lệ đúng toàn diện.  ",
             f"**Độ trễ `ChatLab.answer()` (không gồm tải Data v4):** "
             f"median {median(latencies):.3f} ms, min {min(latencies):.3f} ms, "
             f"max {max(latencies):.3f} ms trên {len(latencies)} lượt; "
             "máy/chế độ offline của lần đo này.  ",
             "**API thật/chi phí model:** 0 lượt gọi; không có số đo độ trễ/chi phí live. "
             "Lượt Jev/writer giả lập được ghi riêng từng ca.", "",
             "## Kiểm kê FAQ hiện có (chỉ đọc)", ""]
    if inventory["exists"]:
        lines.extend([f"- SQLite rows: **{inventory['rows']}**; trạng thái: "
                      f"`{json.dumps(inventory['status_counts'], ensure_ascii=False)}`; "
                      f"parameterized: {inventory['parameterized_rows']}.",
                      f"- Khóa đã đánh dấu parameterized: "
                      f"{', '.join('`' + key + '…`' for key in inventory['parameterized_keys']) or 'không có'}. "
                      "Cần xem lại khả năng dùng chung ở phần xử lý FAQ cũ.",
                      f"- Khóa có câu chuẩn chứa dấu hiệu hồ sơ/tham số cần xem lại: "
                      f"{', '.join('`' + key + '…`' for key in inventory['profile_like_keys']) or 'không phát hiện bằng bộ lọc thô'}. "
                      "Đây là cờ rà soát, chưa phải kết luận rò dữ liệu; không in câu gốc.",
                      f"- SHA-256 trước/sau đọc: `{inventory['sha256']}`; "
                      f"không thay đổi: `{inventory['hash_unchanged']}`."])
    else:
        lines.append("- Chưa có `state/faq.sqlite3`; không có bản ghi để kiểm kê.")
    lines.extend(["", "## Tóm tắt từng ca", "",
                  "| Ca | Chế độ | Kiểm tra quan sát | Route cuối | Nguồn cuối |",
                  "| --- | --- | --- | --- | ---: |"])
    for item in observed:
        last = item["turns"][-1]
        lines.append(f"| `{item['case_id']}` | {item['mode']} | "
                     f"{'đạt' if not item['check_failures'] else 'chưa đạt'} | "
                     f"`{last['route']}` | {len(last['source_ids'])} |")
    lines.extend(["", "## Quan sát chi tiết", ""])
    for item in observed:
        case = by_id[item["case_id"]]
        lines.extend([f"### `{case.case_id}`", "", f"- **Kỳ vọng độc lập:** {case.target}",
                      f"- **Kiểm tra proxy:** {'đạt' if not item['check_failures'] else 'chưa đạt: ' + '; '.join(item['check_failures'])}",
                      f"- **FAQ cuối ca:** {item['faq_items']} mục; API thật: {item['real_api_calls']}; "
                      f"Jev giả: {item['simulated_jev_calls']}; writer giả: {item['simulated_writer_calls']}."])
        for index, turn in enumerate(item["turns"], 1):
            lines.extend([f"- **Lượt {index}:** `{_cell(turn['question'])}`; "
                          f"route `{turn['route']}`; intents `{turn['intents']}`; "
                          f"status `{turn['statuses']}`; "
                          f"source IDs `{turn['source_ids']}`; "
                          f"slots `{json.dumps(turn['slots'], ensure_ascii=False)}`; "
                          f"{turn['latency_ms']:.3f} ms.",
                          "  - Đáp án quan sát: " + _cell(turn["answer"])])
        lines.append("")
    lines.extend(["## Holdout chưa chạy", "",
                  "Các ca này chỉ được ghi nhãn trước; chưa chạy, chưa dùng để sửa rule/prompt.", ""])
    for case in CASES:
        if case.split == "holdout":
            lines.append(f"- `{case.case_id}` — {_cell(' → '.join(case.turns))}: {case.target}")
    lines.extend(["", "## Giới hạn", "",
                  "- Đây là một lần đo trên runtime tại thời điểm chạy, không phải kết quả của thiết kế FAQ gate mới. "
                  "Kiểm tra proxy không bao phủ hết tính đúng của câu trả lời; xem đáp án và nguồn từng ca.",
                  "- Chưa chạy Jev/writer API thật; không ước lượng số call, token, chi phí hoặc độ trễ live từ số offline.",
                  "- Kho FAQ thật chỉ được kiểm kê metadata bằng SQLite read-only; các ca đánh giá không dùng bản ghi thật.",
                  ""])
    return "\n".join(lines)


def main() -> int:
    data = DataSource(DATA)
    inventory = inspect_faq_read_only()
    observed = run_development(data)
    report = render_report(observed, inventory=inventory, data=data,
                           generated_at=datetime.now(ZoneInfo("Asia/Bangkok")).isoformat())
    REPORT.write_text(report, encoding="utf-8")
    summary = {"cases": len(observed), "checks_passed": sum(not x["check_failures"] for x in observed),
               "checks_failed": sum(bool(x["check_failures"]) for x in observed),
               "holdout_not_run": sum(c.split == "holdout" for c in CASES),
               "faq_read_only_unchanged": inventory.get("hash_unchanged"),
               "report": str(REPORT)}
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
