"""Live replay of existing fixtures. Expectations never enter model prompts.

Route scoring checks tool families, not legacy intent metadata. Semantic correctness
is deliberately separate: verifier_pass alone does not prove the answer is correct.
"""
import argparse
import asyncio
import json
from collections import Counter
from pathlib import Path

from app.agent.tool_calling.model_client import ModelClient
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState

ROOT = Path(__file__).resolve().parents[1]
FAMILIES = {
    "recommendation": {"search_vehicles", "get_catalog_overview", "get_cheapest_vehicles"},
    "lookup": {"get_vehicle", "compare_vehicles", "search_policy_rag"},
    "comparison": {"compare_vehicles", "get_vehicle"},
    "policy": {"search_policy_rag", "get_battery_policy", "get_vehicle"},
    "calculation": {"compare_with_gasoline", "estimate_ownership_cost", "estimate_installment"},
    "purchase": {"handoff_to_human"},
    "complaint": {"create_complaint_ticket", "handoff_to_human"},
    "showroom": {"find_showrooms"},
    "conversation": set(),
}
# Evaluation-only rubric for the public 100-question benchmark, fixed before run.
CONSULTATION_GROUPS = {
    "recommendation": [1, 2, 3, 4, 6, 7, 10, 11, 15, 16, 17, 18, 20, 21, 23, 24, 25, 28, 30, 31, 37, 74, 80],
    "comparison": [5, 39, 77, 78],
    "policy": [51, 55, 56, 60, 66, 67, 68, 70, 84, 85, 86, 88, 89, 92, 95, 97, 100],
    "calculation": [61, 62, 63, 64, 69, 81, 82, 83, 87, 90],
    "purchase": [91, 96], "showroom": [93, 94, 99],
}
INTENT_FAMILY = {
    "recommend_vehicle": "recommendation", "vehicle_info": "lookup", "compare_vehicles": "comparison",
    "compare_with_gasoline": "calculation", "cost_estimate": "calculation",
    "battery_policy": "policy", "installment_info": "calculation",
    "installment_request": "purchase", "deposit_request": "purchase", "complaint": "complaint",
    "find_showroom": "showroom", "smalltalk": "conversation", "out_of_scope": "conversation",
    "unclear": "conversation",
}


class TracedClient(ModelClient):
    def __init__(self, settings):
        super().__init__(settings)
        self.proposals, self.results, self.messages = [], {}, []

    async def complete(self, messages, tools, **kwargs):
        for msg in messages:
            if msg.get("role") == "tool":
                self.results[msg["tool_call_id"]] = json.loads(msg["content"])
        result, usage = await super().complete(messages, tools, **kwargs)
        self.proposals.extend(result.get("tool_calls") or [])
        self.messages.append(result)
        return result, usage


def fixtures():
    cases = []
    public = json.loads((ROOT / "chat_cli_lab/benchmark/consultation_100_cases.json").read_text(encoding="utf-8"))
    for case in public["cases"]:
        family = next((name for name, ids in CONSULTATION_GROUPS.items() if int(case["id"]) in ids), "lookup")
        cases.append({"id": "C" + case["id"], "suite": "consultation100", "turns": [case["question"]],
                      "family": family, "expected_answer": case["expected_answer"]})
    for line in (ROOT / "eval/cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            case = json.loads(line)
            cases.append({**case, "suite": "pipeline64", "family": INTENT_FAMILY[case["expect"]["intent"]]})
    return cases


def score(case, turns):
    last = turns[-1]
    tools = {call["function"]["name"] for call in last["proposals"]}
    expected = FAMILIES[case["family"]]
    reasons = []
    if case["family"] == "conversation":
        route = "pass" if not tools else "review"
        if tools:
            reasons.append("conversation_called_tools")
    elif tools.intersection(expected):
        route = "pass"
    elif not tools:
        route = "review"
        reasons.append("no_tool_check_clarification_or_missing_route")
    else:
        route = "fail"
        reasons.append("wrong_tool_family")
    errors = [result.get("error") for result in last["tool_results"].values() if result.get("error")]
    if errors:
        reasons.extend(sorted(set(errors)))
    if last["metrics"]["stop_reason"] not in {"completed"}:
        reasons.append(last["metrics"]["stop_reason"])
    if last["metrics"]["clarify"] and case["family"] in {"purchase", "complaint"}:
        reasons.append("confirmation_gate_expected_native_policy")
    return {"route": route, "reasons": reasons,
            "response_completed": last["metrics"]["stop_reason"] == "completed",
            "verifier_pass": last["metrics"]["verifier_pass"],
            "semantic_answer": "not_automatically_scored"}


def write_summary(rows, directory):
    summary = {}
    for suite in ("consultation100", "pipeline64", "all"):
        selected = [row for row in rows if suite == "all" or row["suite"] == suite]
        summary[suite] = {
            "cases": len(selected), "route": dict(Counter(row["score"]["route"] for row in selected)),
            "response_completed": sum(row["score"]["response_completed"] for row in selected),
            "verifier_pass": sum(row["score"]["verifier_pass"] for row in selected),
            "model_requests": sum(turn["metrics"]["model_call_count"] for row in selected for turn in row["turn_results"]),
            "input_tokens": sum(turn["metrics"]["input_tokens"] or 0 for row in selected for turn in row["turn_results"]),
            "output_tokens": sum(turn["metrics"]["output_tokens"] or 0 for row in selected for turn in row["turn_results"]),
            "reasons": dict(Counter(reason for row in selected for reason in row["score"]["reasons"])),
        }
    (directory / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


async def evaluate(args):
    directory = ROOT / args.output
    directory.mkdir(parents=True, exist_ok=True)
    cases = fixtures()
    if args.suite != "all":
        cases = [case for case in cases if case["suite"] == args.suite]
    if args.limit:
        cases = cases[:args.limit]
    (directory / "rubric.json").write_text(json.dumps({"families": {k: sorted(v) for k, v in FAMILIES.items()},
        "cases": cases, "note": "Route-family screening only; pass does not prove correct arguments or answer."},
        ensure_ascii=False, indent=2), encoding="utf-8")
    semaphore = asyncio.Semaphore(args.concurrency)
    rows = []
    with (directory / "results.jsonl").open("w", encoding="utf-8") as stream:
        async def one(case):
            async with semaphore:
                state = ConversationState(session_id="route-eval-" + case["id"], runtime="native")
                turns = []
                for question in case["turns"]:
                    client = TracedClient(get_settings())
                    try:
                        metrics, saved = await run_turn(state, question, client=client)
                    finally:
                        await client.close()
                    state = ConversationState.model_validate(saved)
                    turns.append({"question": question, "metrics": metrics, "proposals": client.proposals,
                                  "tool_results": client.results, "model_messages": client.messages})
                row = {**case, "turn_results": turns, "score": score(case, turns)}
                rows.append(row)
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                stream.flush()
                write_summary(rows, directory)
                print(f'{len(rows):03d}/{len(cases)} {case["id"]} route={row["score"]["route"]} '
                      f'stop={turns[-1]["metrics"]["stop_reason"]}', flush=True)
        await asyncio.gather(*(one(case) for case in cases))
    print(json.dumps(write_summary(rows, directory), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--suite", choices=["all", "consultation100", "pipeline64"], default="all")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--concurrency", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--output", default="reports/native_route_benchmark")
    args = parser.parse_args()
    if not args.live:
        parser.error("Live provider requests require --live")
    asyncio.run(evaluate(args))
