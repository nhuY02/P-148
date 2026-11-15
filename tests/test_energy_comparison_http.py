"""HTTP JSON/SSE round trips preserve owned energy draft through the real DB."""
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from tests.test_native_tool_calling import ScriptedClient, answer, tool


def test_json_and_sse_keep_same_conversation_and_complete_estimate(monkeypatch):
    import app.main as main
    import app.persistence as persistence
    import app.agent.tool_calling.runtime as runtime

    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    persistence.Base.metadata.create_all(engine)
    factory=sessionmaker(engine,expire_on_commit=False)
    monkeypatch.setattr(main,"SessionLocal",factory)
    monkeypatch.setattr(persistence,"SessionLocal",factory)
    cfg=get_settings()
    for key,value in (("app_env","development"),("agent_runtime","native"),("openai_api_key","offline-placeholder"),
                      ("native_window_quota_enabled",False),("native_faq_enabled",False)):
        monkeypatch.setattr(cfg,key,value)
    proposals=iter([{"model_name":"Vero X"},{"comparison_basis":"reference"},
                    {"daily_distance_km":20},{"charging_mode":"home"},{"price_mode":"reference"}])
    async def close(): pass
    def client(_):
        scripted=ScriptedClient(answer(None,tool("compare_with_gasoline",next(proposals))))
        scripted.close=close
        return scripted
    monkeypatch.setattr(runtime,"ModelClient",client)
    with TestClient(main.app) as http:
        first=http.post("/api/v1/chat",json={"message":"Chiếc Vero X so với xe xăng thì có tiết kiệm hơn không em?"})
        assert first.status_code==200
        payload=first.json()
        assert "giả định tham khảo" in payload["response"] and len(payload["suggested_actions"])==2
        conversation_id=payload["conversation_id"]
        headers={"Authorization":f"Bearer {payload['session_token']}"}
        for message in ("Dùng giả định tiêu hao xe xăng tham khảo","Chị đi 20 km/ngày","Sạc tại nhà"):
            response=http.post("/api/v1/chat",headers=headers,json={"message":message,"conversation_id":conversation_id})
            assert response.status_code==200
            assert response.json()["conversation_id"]==conversation_id
        stream=http.post("/api/v1/chat/stream",headers=headers,
                         json={"message":"Chọn dùng giá tham chiếu có ngày để mô phỏng","conversation_id":conversation_id})
        assert stream.status_code==200
        events=[json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
        complete=next(event["data"] for event in events if event["type"]=="complete")
        assert "đồng/tháng" in complete["response"] and "không phải giá hiện hành" in complete["response"]
        assert complete["conversation_id"]==conversation_id and complete["sources"]
        state=persistence.get_session(conversation_id)
        assert state["native_memory"]["energy_draft"]["daily_distance_km"]==20
        assert state["native_memory"]["last_stop_reason"]=="energy_comparison"
        assert len(state["history"])==10
    engine.dispose()
