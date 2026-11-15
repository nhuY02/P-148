"""Measure exact FAQ coverage of existing questions, without any model requests.

Only the first turn of each pipeline fixture is screened independently. Misses
are recorded as native_required; this runner does not evaluate LLM fallbacks.
"""
import asyncio
import json
from collections import Counter
from pathlib import Path

from app.agent.tool_calling import faq
from app.agent.tool_calling.registry import build_registry
from app.config import get_settings
from app.nlu.schema import ConversationState

ROOT = Path(__file__).resolve().parents[1]


async def main():
    cfg = get_settings()
    registry = build_registry()
    bank = json.loads(faq.BANK.read_text(encoding="utf-8"))
    seed = [("seed20", e["id"], e["aliases"][0].format(model="Kyo")) for e in bank["entries"]]
    public = json.loads((ROOT / "chat_cli_lab/benchmark/consultation_100_cases.json").read_text(encoding="utf-8"))
    cases = seed + [("consultation100", c["id"], c["question"]) for c in public["cases"]]
    cases += [("pipeline64_first_turn", c["id"], c["turns"][0]) for c in
              (json.loads(line) for line in (ROOT / "eval/cases.jsonl").read_text(encoding="utf-8").splitlines() if line.strip())]
    rows = []
    for suite, case_id, question in cases:
        result = await faq.try_answer(ConversationState(session_id="faq-eval-" + case_id), question, registry, cfg)
        metrics = result[0] if result else None
        rows.append({"suite": suite, "id": case_id, "question": question,
                     "route": "faq" if result else "native_required",
                     "faq_id": metrics["faq_id"] if metrics else None,
                     "model_calls": metrics["model_call_count"] if metrics else None,
                     "reply": metrics["reply"] if metrics else None})
    summary = {suite: {"cases": sum(r["suite"] == suite for r in rows),
                       "routes": dict(Counter(r["route"] for r in rows if r["suite"] == suite))}
               for suite in ("seed20", "consultation100", "pipeline64_first_turn")}
    report = {"faq_enabled": cfg.native_faq_enabled, "summary": summary, "rows": rows,
              "note": "Exact coverage only. Misses were not sent to a model; no end-to-end semantic accuracy or actual baseline savings is claimed."}
    (ROOT / "reports/native_faq_coverage.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
