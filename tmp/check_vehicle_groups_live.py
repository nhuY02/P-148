"""Live group discovery using synthetic in-memory conversations only."""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState
from app.tools import catalog


async def main():
    get_settings().native_faq_enabled = False
    records = []
    payload = None
    cases = [("evo có những dòng nào", "Evo"), ("evo có những dòng nào", "Evo"),
             ("VinFast Evo gồm những mẫu nào?", "Evo"), ("Feliz có các mẫu nào?", "Feliz"),
             ("Amio có những phiên bản nào?", "Amio"), ("Evo Grand gồm những phiên bản nào?", "Evo Grand")]
    for message, group in cases:
        expected = [r["vehicle_id"] for r in catalog.catalog() if r.get("status") == "active" and
                    (r["name"] == group or r["name"].startswith(group + " "))]
        result, state = await run_turn(ConversationState(session_id="group-live-synthetic"), message)
        ids = [r["vehicle_id"] for r in result.get("recommendations", [])]
        passed = result["stop_reason"] == "vehicle_group" and result["verifier_pass"] and ids == expected
        reply = result.get("answer_text", result["reply"])
        if group == "Evo":
            passed = passed and "14,400,000 VND" in reply and "78 km" in reply and "chưa tra cứu" not in reply
            payload = {"response": reply, "recommendations": result["recommendations"],
                       "sources": [], "suggested_actions": [], "conversation_id": "group-live-synthetic"}
        record = {"message": message, "passed": passed, "model_count": len(ids), "stop_reason": result["stop_reason"],
                  "model_calls": result["model_calls"], "tool_steps": result["tool_steps"]}
        records.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
    (ROOT / "reports/vehicle-groups-2026-10-19.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    if payload:
        (ROOT / "tmp/advisor-groups-payload.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    assert all(record["passed"] for record in records)


asyncio.run(main())
