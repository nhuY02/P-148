"""One synthetic live turn; no persisted conversation or business records."""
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
    result, _ = await run_turn(ConversationState(session_id="card-alignment-synthetic"),
                               "Chiếc xe rẻ nhất bên mình là chiếc nào?")
    ids = [card["vehicle_id"] for card in result["recommendations"]]
    assert result["verifier_pass"], result["stop_reason"]
    assert set(ids) == {"vinfast-amio", "vinfast-amio-s"}, ids
    payload = {"response": result["answer_text"], "recommendations": result["recommendations"],
               "sources": [], "suggested_actions": [], "conversation_id": "card-alignment-synthetic"}
    (ROOT / "tmp/advisor-cards-payload.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"passed": True, "vehicle_ids": ids, "model_calls": result["model_calls"]}))


asyncio.run(main())
