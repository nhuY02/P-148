"""Post-run diagnostics, kept separate from the frozen route-family rubric."""
import json
import re
from collections import Counter
from pathlib import Path

from app.verifier import verify


def analyze(directory):
    rows = [json.loads(line) for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines() if line]
    diagnostics = []
    for row in rows:
        turns = row["turn_results"]
        last = turns[-1]
        errors = Counter(result.get("error") for turn in turns for result in turn["tool_results"].values()
                         if result.get("error"))
        drafts = [msg["content"] for msg in last["model_messages"] if msg.get("content")]
        evidence = [result["data"] for result in last["tool_results"].values()
                    if result.get("status") in {"success", "ok", "estimate"} and "data" in result]
        failures = verify(drafts[-1], evidence)[1] if drafts else []
        user_numbers = set(re.findall(r"\d+(?:[.,]\d+)*", " ".join(row["turns"])))
        echoed_rejections = [reason for reason in failures if reason.startswith("unsupported_number:")
                             and reason.split(":", 1)[1] in user_numbers]
        diagnostic = {
            "id": row["id"], "suite": row["suite"], "question": row["turns"][-1],
            "family": row["family"], "route_family": row["score"]["route"],
            "stop_reason": last["metrics"]["stop_reason"],
            "tools_proposed": [call["function"]["name"] for call in last["proposals"]],
            "tools_successful": last["metrics"]["used_tools"],
            "tool_errors_all_turns": dict(errors), "verifier_failures_replayed": failures,
            "user_number_rejections": echoed_rejections,
            "reply": last["metrics"]["reply"],
        }
        diagnostic["route_and_response_screen_pass"] = (
            row["score"]["route"] == "pass" and last["metrics"]["stop_reason"] == "completed"
            and not errors
        )
        diagnostics.append(diagnostic)
    (directory / "diagnostics.json").write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {}
    for suite in ("consultation100", "pipeline64", "all"):
        chosen = [item for item in diagnostics if suite == "all" or item["suite"] == suite]
        summary[suite] = {
            "cases": len(chosen), "route_family": dict(Counter(item["route_family"] for item in chosen)),
            "stop_reasons": dict(Counter(item["stop_reason"] for item in chosen)),
            "route_and_response_screen_pass": sum(item["route_and_response_screen_pass"] for item in chosen),
            "cases_with_user_number_rejections": sum(bool(item["user_number_rejections"]) for item in chosen),
            "cases_with_tool_errors": sum(bool(item["tool_errors_all_turns"]) for item in chosen),
            "note": "Broad tool-family screening; neither pass proves semantic answer correctness. Numeric replay may omit tool output not sent to a subsequent model request.",
        }
    (directory / "diagnostic_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    analyze(Path("reports/native_route_benchmark"))
