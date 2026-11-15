"""Opt-in by manual execution: synthetic chained provider calls, no DB writes."""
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
    cases = []
    for i in range(3):
        cases.append((f"group_chain_{i+1}", [("Kinet có những dòng nào?", "vehicle_group", "Kinet"),
            ("Evo thì sao em?", "vehicle_group", "Evo"), ("Amio thì sao em?", "vehicle_group", "Amio")]))
    cases.append(("price_chain", [("Kinet giá bao nhiêu?", "vehicle_facts", "Kinet"),
        ("Evo thì sao em?", "vehicle_facts", "Evo"), ("Amio thì sao em?", "vehicle_facts", "Amio")]))
    cases.append(("explicit_task_switch", [("Evo có những dòng nào?", "vehicle_group", "Evo"),
        ("Amio sạc mấy tiếng?", "vehicle_facts", "Amio"),
        ("Còn Kyo chị cũng muốn biết như vậy", "vehicle_facts", "Kyo"),
        ("Evo giá bao nhiêu?", "vehicle_facts", "Evo"), ("Amio thì sao em?", "vehicle_facts", "Amio")]))
    records, transcripts = [], []
    semaphore = asyncio.Semaphore(2)
    async def check(name, steps):
        async with semaphore:
            state = ConversationState(session_id="followup-synthetic-" + name)
            for message, reason, subject in steps:
                result, saved = await run_turn(state, message)
                state = ConversationState.model_validate(saved)
                topic = state.native_memory.get("read_topic", {})
                expected_fields = ["charge_time"] if message.startswith(("Amio sạc", "Còn Kyo")) else ["price"] if reason == "vehicle_facts" else ["price", "range"]
                passed = (result["stop_reason"] == reason and result["verifier_pass"] and
                          topic.get("subject") == subject and topic.get("fields") == expected_fields)
                if reason == "vehicle_group":
                    passed = passed and len(result["recommendations"]) == {"Kinet": 1, "Evo": 7, "Amio": 3}[subject]
                record = {"case": name, "message": message, "passed": passed, "stop_reason": result["stop_reason"],
                          "subject": topic.get("subject"), "fields": topic.get("fields"), "model_calls": result["model_calls"]}
                records.append(record)
                transcripts.append({**record, "response": result.get("answer_text", result["reply"]),
                    "recommendations": result.get("recommendations", [])})
                print(json.dumps(record, ensure_ascii=False), flush=True)
    await asyncio.gather(*(check(name, steps) for name, steps in cases))
    (ROOT / "reports/advisor-followup-2026-10-19.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "tmp/advisor-followup-transcripts.json").write_text(json.dumps(transcripts, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"passed": sum(record["passed"] for record in records), "total": len(records)}))
    assert all(record["passed"] for record in records)


asyncio.run(main())
