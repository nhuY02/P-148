"""Opt-in live semantic scope evaluation. No tools or database writes.

Run: python scripts/check_advisor_scope.py --live --repeat 2
Uses configured provider credentials without printing them.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent.tool_calling.model_client import ModelClient
from app.agent.tool_calling.scope import ScopeDecision, scope_messages
from app.config import get_settings
from app.nlu.schema import ConversationState


async def evaluate(repeat):
    cfg = get_settings()
    if not cfg.openai_api_key:
        print("No provider credential configured; live evaluation not run.")
        return 2
    cases = json.loads((ROOT / "eval/advisor_scope.json").read_text(encoding="utf-8"))
    client = ModelClient(cfg)
    semaphore = asyncio.Semaphore(3)

    async def check(case, iteration):
        service = None
        date_kind = None
        fact_fields = []
        state = ConversationState(session_id="scope-eval", history=case.get("history", []),
                                  last_models=case.get("models", []), native_memory=case.get("memory", {}))
        try:
            async with semaphore:
                response, _ = await client.complete(scope_messages(state, case["message"]), [],
                    timeout=cfg.llm_timeout_seconds, allow_tools=False, scope=True)
            understanding = ScopeDecision.model_validate_json(response.get("content") or "")
            actual = understanding.decision
            service = understanding.service_inquiry
            date_kind = understanding.date_request
            fact_fields = understanding.fact_request.fields if understanding.fact_request else []
        except Exception as exc:
            actual = "error:" + type(exc).__name__
        passed = actual == case["expected"] and ("service_inquiry" not in case or service == case["service_inquiry"])
        passed = passed and ("date_request" not in case or date_kind == case["date_request"])
        passed = passed and set(case.get("fact_fields_contains", [])) <= set(fact_fields)
        print(json.dumps({"id": case["id"], "iteration": iteration, "expected": case["expected"],
                          "actual": actual, "service_inquiry": service, "date_request": date_kind,
                          "fact_fields": fact_fields, "passed": passed}), flush=True)
        return passed

    try:
        results = await asyncio.gather(*(check(case, iteration + 1)
            for iteration in range(repeat) for case in cases))
    finally:
        await client.close()
    print(f"Passed {sum(results)}/{len(results)} scope checks")
    return 0 if all(results) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Allow billable requests to configured provider")
    parser.add_argument("--repeat", type=int, default=1, choices=range(1, 6))
    args = parser.parse_args()
    if not args.live:
        parser.error("Pass --live to explicitly enable provider calls")
    sys.exit(asyncio.run(evaluate(args.repeat)))
