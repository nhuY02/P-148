"""Opt-in live finance routing check; no database and no write tools.

Run: python -m eval.native_finance_smoke --live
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


async def evaluate():
    registry = {name: spec for name, spec in build_registry().items() if not spec.writes}
    rows = []
    questions = [
        "Ước tính trả góp Amio, trả trước 8 triệu, kỳ hạn mong muốn 12 tháng, tôi chọn lãi suất giả định 12%/năm để mô phỏng.",
        "Tôi muốn đề xuất đặt cọc Amio 1 triệu. Tôi muốn được chọn tự điền form hoặc nhờ AI hỗ trợ.",
    ]
    for index, question in enumerate(questions):
        client = ModelClient(get_settings())
        try:
            metrics, _ = await run_turn(ConversationState(session_id=f"finance-live-{index}", runtime="native"),
                                        question, registry=registry, client=client)
        finally:
            await client.close()
        row = {"question": question, **{key: metrics.get(key) for key in (
            "reply", "used_tools", "suggested_actions", "stop_reason", "verifier_pass", "model_calls", "retry_count", "latency_ms")}}
        row["passed"] = ("prepare_finance_options" in metrics["used_tools"] and metrics["verifier_pass"]
                         and len(metrics.get("suggested_actions", [])) == 2)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=True), flush=True)
    Path("reports/native_finance_smoke.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return all(row["passed"] for row in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    if not parser.parse_args().live:
        parser.error("Pass --live to permit configured provider requests")
    raise SystemExit(0 if asyncio.run(evaluate()) else 1)
