"""Opt-in live check of the configured provider; no database or write tools.

Run: python -m eval.native_tool_smoke --live
"""
import argparse
import asyncio
import json
from pathlib import Path

from app.agent.tool_calling.model_client import ModelClient
from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState
from app.tools.catalog import get_vehicle, value


async def evaluate():
    registry = {name: spec for name, spec in build_registry().items() if not spec.writes}
    state = ConversationState(session_id="native-live-smoke", runtime="native")
    cases = [
        ("Kyo có những màu gì?", {"get_vehicle"}),
        ("So sánh Kyo và Viper về giá và quãng đường đi được.", {"compare_vehicles", "get_vehicle"}),
        ("Còn mẫu thứ hai thì tốc độ tối đa bao nhiêu?", {"get_vehicle", "compare_vehicles"}),
    ]
    results = []
    class TracedClient(ModelClient):
        async def complete(self, *args, **kwargs):
            result, usage = await super().complete(*args, **kwargs)
            self.trace.append(result)
            return result, usage

    for question, expected in cases:
        client = TracedClient(get_settings())
        client.trace = []
        try:
            metrics, saved = await run_turn(state, question, registry=registry, client=client)
        finally:
            await client.close()
        state = ConversationState.model_validate(saved)
        row = {"question": question, "reply": metrics["reply"],
               **{key: metrics[key] for key in ("used_tools", "model_call_count", "tool_steps",
                                               "verifier_pass", "stop_reason", "cost_usd", "latency_ms")}}
        row["passed"] = bool(expected.intersection(metrics["used_tools"])) and metrics["verifier_pass"] and metrics["stop_reason"] == "completed"
        row["model_messages"] = client.trace
        if len(results) == 0:
            colors = value(get_vehicle("Kyo")["vehicle"]["colors"])
            row["passed"] &= any(color.casefold() in metrics["reply"].casefold() for color in colors)
        results.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != "model_messages"}, ensure_ascii=True), flush=True)
        if metrics["stop_reason"] == "provider_or_runtime_error":
            break
    report = Path("reports/native_tool_smoke.json")
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return all(row["passed"] for row in results) and len(results) == len(cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Allow requests to configured provider")
    args = parser.parse_args()
    if not args.live:
        parser.error("This check requires --live and uses provider tokens.")
    raise SystemExit(0 if asyncio.run(evaluate()) else 1)
