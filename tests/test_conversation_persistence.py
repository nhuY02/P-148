import os

os.environ["DATABASE_URL"] = "sqlite://"

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import persistence


def test_session_state_isolated_and_turn_save_retry_is_idempotent(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    persistence.Base.metadata.create_all(engine)
    monkeypatch.setattr(persistence, "SessionLocal", sessionmaker(engine, expire_on_commit=False))
    state = {
        "session_id": "session-a",
        "slots": {"budget_million": 12.0},
        "last_models": ["Evo"],
        "history": [{"role": "user", "content": "Tôi cần xe"}],
        "pending_clarification": {"intent": "recommend_vehicle", "missing": ["daily_km"]},
        "total_cost_usd": 0.01,
    }
    metrics = {
        "intent": "recommend_vehicle",
        "model": "test-model",
        "input_tokens": 4,
        "output_tokens": 2,
        "cost_usd": 0.01,
        "latency_ms": 20,
    }

    persistence.save_turn("session-a", state, "Tôi cần xe", "Bạn đi bao xa?", metrics)
    persistence.save_turn("session-a", state, "Tôi cần xe", "Bạn đi bao xa?", metrics)

    assert persistence.get_session("session-a")["pending_clarification"] == state["pending_clarification"]
    assert persistence.get_session("session-b") is None
    with persistence.SessionLocal() as db:
        assert len(db.scalars(select(persistence.MessageRow)).all()) == 2
        # A rule/template turn is not an LLM call and must not create a fake $0 row.
        assert len(db.scalars(select(persistence.LLMCallRow)).all()) == 0
    engine.dispose()
