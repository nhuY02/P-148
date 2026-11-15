"""Synthetic live name-resolution checks; no persisted sessions or leads."""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState


async def main():
    get_settings().native_faq_enabled = False
    checks = []
    for message, model in [("Giá VinFast Amio là bao nhiêu?", "Amio"),
                            ("Giá Amio bao nhiêu?", "Amio"),
                            ("Giá VINFAST   Amio   S2 bao nhiêu?", "Amio S2"),
                            ("VinFast Kyo giá bao nhiêu?", "Kyo")]:
        result, state = await run_turn(ConversationState(session_id="shared-names-synthetic"), message)
        passed = result["stop_reason"] == "vehicle_facts" and result["verifier_pass"] and state["last_models"] == [model]
        record = {"message": message, "expected_model": model, "passed": passed, "stop_reason": result["stop_reason"]}
        checks.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
    (ROOT / "reports/vehicle-name-resolution-2026-10-19.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding="utf-8")
    assert all(check["passed"] for check in checks)


asyncio.run(main())
