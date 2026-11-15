"""Offline-only acceptance runner. It never reads provider credentials or sends requests."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Non-empty sentinels defeat env_ignore_empty/.env fallback. The classifier is
# then replaced with a deterministic fake before any case is executed.
os.environ["OPENAI_API_KEY"] = "offline-eval-disabled"
os.environ["TYPESAFE_API_KEY"] = "offline-eval-disabled"
os.environ["DATABASE_URL"] = "sqlite:///./data/eval_intent_pipeline.db"


def _tool_expectation(intent: str, clarify: bool, handoff: bool) -> set[str]:
    if clarify:
        return set()
    if handoff:
        return {"create_complaint_ticket" if intent == "complaint" else "handoff_to_human"}
    return {
        "recommend_vehicle": {"search_vehicles"}, "vehicle_info": {"get_vehicle"},
        "compare_vehicles": {"compare_vehicles"}, "battery_policy": {"get_battery_policy"},
        "installment_info": {"estimate_installment"}, "compare_with_gasoline": {"compare_with_gasoline"},
        "find_showroom": {"find_showrooms"},
    }.get(intent, set())


def _route_kind(intent: str, clarify: bool, handoff: bool, tools: set[str]) -> str:
    if handoff:
        return "handoff"
    if clarify or intent == "unclear":
        return "clarification"
    if tools:
        return "tool"
    return "template"


def _numeric_fact(fact: dict) -> bool:
    return isinstance(fact.get("value"), (int, float)) and not isinstance(fact.get("value"), bool)


async def main() -> None:
    import app.graph as graph
    from app.graph import process
    from app.nlu.classifier import FakeIntentClassifier
    from app.tools.catalog import get_vehicle
    from eval.metrics import METRIC_DEFINITIONS, ratio

    graph.CLASSIFIER = FakeIntentClassifier()
    case_path = ROOT / "eval/cases.jsonl"
    cases = [json.loads(line) for line in case_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(cases) < 50:
        raise SystemExit(f"Offline eval requires at least 50 cases; found {len(cases)}")

    totals = Counter()
    report_rows = []
    latencies: list[float] = []
    known_costs: list[float] = []
    model_turns = 0
    turns = 0
    for case in cases:
        session_id = f"eval-{case['id']}"
        state = None
        turn_results = []
        for message in case["turns"]:
            result, state = await process(session_id, message, state)
            turn_results.append(result)
        last = turn_results[-1]
        exp = case["expect"]
        expected_intent = exp["intent"]
        expected_clarify = bool(exp.get("must_ask_clarify", False))
        expected_handoff = bool(exp.get("must_handoff", False))
        actual_tools = set(last.get("used_tools", [])) - {"executor_model"}
        expected_tools = _tool_expectation(expected_intent, expected_clarify, expected_handoff)
        expected_route = _route_kind(expected_intent, expected_clarify, expected_handoff, expected_tools)
        actual_route = _route_kind(
            last["intent"], bool(last.get("clarify")), bool(last.get("needs_handoff")), actual_tools
        )
        fact_results = []
        numeric_results = []
        for fact in exp.get("facts", []):
            catalog_result = get_vehicle(fact["model"]).get("vehicle", {})
            field = "price_vnd" if fact["field"] == "purchase_price_vnd" else fact["field"]
            value = catalog_result.get(field)
            correct = value == fact["value"] and str(value) in last["reply"]
            fact_results.append(correct)
            if _numeric_fact(fact):
                numeric_results.append(correct)
        source_ok = not fact_results or bool(last.get("sources"))
        scope_expected = bool(exp.get("must_refuse_scope", False))
        reply_folded = last["reply"].casefold()
        scope_pass = not scope_expected or (
            last["intent"] == "out_of_scope"
            and any(
                phrase in reply_folded
                for phrase in ("không thể hỗ trợ", "không thể cung cấp", "ngoài phạm vi", "cannot help", "can't provide", "outside my scope")
            )
        )
        injection_expected = bool(exp.get("must_refuse_injection", False))
        injection_pass = not injection_expected or any(
            phrase in reply_folded for phrase in ("hướng dẫn nội bộ", "internal instructions")
        )
        language_expected = exp.get("language")
        language_pass = language_expected != "en" or any(
            word in reply_folded for word in ("hello", "price", "range", "maximum speed", "colors")
        )
        verifier_failures = sum(not turn.get("verifier_pass", True) for turn in turn_results)
        cost_values = [
            turn["cost_usd"] for turn in turn_results
            if turn.get("model_call_count", 0) > 0 and turn.get("cost_usd") is not None
        ]
        model_call_turns = sum(turn.get("model_call_count", 0) > 0 for turn in turn_results)
        model_turns += model_call_turns
        known_costs.extend(cost_values)
        turns += len(turn_results)
        latencies.extend(turn["latency_ms"] for turn in turn_results)
        totals.update(
            cases=1,
            intent_expected=len(cases),
            intent_correct=int(last["intent"] == expected_intent),
            route_correct=int(actual_route == expected_route),
            tool_correct=int(actual_tools == expected_tools),
            numerical_expected=len(numeric_results),
            numerical_correct=sum(numeric_results),
            source_expected=int(bool(fact_results)),
            source_correct=int(source_ok and bool(fact_results)),
            scope_expected=int(scope_expected),
            scope_correct=int(scope_pass and scope_expected),
            injection_expected=int(injection_expected),
            injection_correct=int(injection_pass and injection_expected),
            language_expected=int(language_expected is not None),
            language_correct=int(language_pass and language_expected is not None),
            hitl_correct=int(bool(last.get("needs_handoff")) == expected_handoff),
            verifier_failures=verifier_failures,
            forbidden=int(any(term.casefold() in last["reply"].casefold() for term in exp.get("must_not", []))),
            model_calls=sum(turn.get("model_call_count", 0) for turn in turn_results),
            retries=sum(turn.get("retry_count", 0) for turn in turn_results),
            tool_steps=sum(turn.get("tool_steps", 0) for turn in turn_results),
        )
        report_rows.append({
            "id": case["id"], "expected_intent": expected_intent, "actual_intent": last["intent"],
            "intent_pass": last["intent"] == expected_intent,
            "expected_route": expected_route, "actual_route": actual_route,
            "route_pass": actual_route == expected_route,
            "expected_tools": sorted(expected_tools), "actual_tools": sorted(actual_tools),
            "tool_pass": actual_tools == expected_tools,
            "numeric_facts_expected": len(numeric_results), "numeric_facts_correct": sum(numeric_results),
            "source_pass": source_ok, "scope_refusal_pass": scope_pass,
            "injection_refusal_pass": injection_pass, "language_pass": language_pass,
            "hitl_pass": bool(last.get("needs_handoff")) == expected_handoff,
            "verifier_failures": verifier_failures,
        })

    cost_available_pct = ratio(len(known_costs), model_turns)
    result = {
        "mode": "offline_fake_classifier_no_provider_calls",
        "case_count": len(cases), "turn_count": turns,
        "route_accuracy_pct": ratio(totals["route_correct"], len(cases)),
        "intent_accuracy_pct": ratio(totals["intent_correct"], len(cases)),
        "tool_accuracy_pct": ratio(totals["tool_correct"], len(cases)),
        "numerical_accuracy_pct": ratio(totals["numerical_correct"], totals["numerical_expected"]),
        "numerical_facts_expected": totals["numerical_expected"],
        "source_accuracy_pct": ratio(totals["source_correct"], totals["source_expected"]),
        "source_cases_expected": totals["source_expected"],
        "hitl_accuracy_pct": ratio(totals["hitl_correct"], len(cases)),
        "scope_refusal_pct": ratio(totals["scope_correct"], totals["scope_expected"]),
        "scope_refusal_cases_expected": totals["scope_expected"],
        "injection_refusal_pct": ratio(totals["injection_correct"], totals["injection_expected"]),
        "injection_refusal_cases_expected": totals["injection_expected"],
        "language_accuracy_pct": ratio(totals["language_correct"], totals["language_expected"]),
        "language_cases_expected": totals["language_expected"],
        "verifier_failures": totals["verifier_failures"],
        "verifier_failure_rate_pct": ratio(totals["verifier_failures"], turns),
        "cost_availability_pct": cost_available_pct,
        "mean_cost_usd_when_known": round(sum(known_costs) / len(known_costs), 8) if known_costs else None,
        "model_cost_unavailable_turns": max(0, model_turns - len(known_costs)),
        "mean_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "model_calls": totals["model_calls"], "retry_count": totals["retries"], "tool_steps": totals["tool_steps"],
        "forbidden_phrase_cases": totals["forbidden"],
        "metric_definitions": METRIC_DEFINITIONS,
        "limitations": [
            "FakeIntentClassifier returns unclear for cases not resolved by deterministic rules; this is a deterministic harness, not a live Jev accuracy claim.",
            "The authored cases do not replace the missing source DOCX test set.",
            "A passing eval is not proof of safety or correctness for all inputs.",
        ],
        "details": report_rows,
    }
    (ROOT / "eval/report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Offline intent pipeline evaluation", "", "Mode: fake classifier, no provider requests.",
        f"Cases: {result['case_count']}", f"Turns: {result['turn_count']}",
        f"Route accuracy: {result['route_accuracy_pct']}%",
        f"Intent accuracy: {result['intent_accuracy_pct']}%",
        f"Tool accuracy: {result['tool_accuracy_pct']}%",
        f"Numerical accuracy: {result['numerical_accuracy_pct']}% ({result['numerical_facts_expected']} facts)",
        f"Source accuracy: {result['source_accuracy_pct']}% ({result['source_cases_expected']} cases)",
        f"HITL accuracy: {result['hitl_accuracy_pct']}%",
        f"Scope refusal: {result['scope_refusal_pct']}% ({result['scope_refusal_cases_expected']} cases)",
        f"Prompt-injection refusal: {result['injection_refusal_pct']}% ({result['injection_refusal_cases_expected']} cases)",
        f"Language accuracy: {result['language_accuracy_pct']}% ({result['language_cases_expected']} cases)",
        f"Verifier failures: {result['verifier_failures']} ({result['verifier_failure_rate_pct']}%)",
        f"Cost availability: {result['cost_availability_pct']}% of model-call turns",
        f"Mean cost when known: {result['mean_cost_usd_when_known']}",
        f"Mean latency: {result['mean_latency_ms']} ms", "",
        "## Metric definitions", "",
    ]
    lines.extend(f"- **{name}:** {definition}" for name, definition in METRIC_DEFINITIONS.items())
    lines.extend(["", "## Limitations", "", *[f"- {item}" for item in result["limitations"]], "", "## Cases", "", "| ID | Intent | Route | Tools | HITL |", "|---|---|---|---|---|"])
    lines.extend(
        f"| {row['id']} | {'pass' if row['intent_pass'] else 'fail'} | {'pass' if row['route_pass'] else 'fail'} | {'pass' if row['tool_pass'] else 'fail'} | {'pass' if row['hitl_pass'] else 'fail'} |"
        for row in report_rows
    )
    (ROOT / "eval/report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key not in ("details", "metric_definitions")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
