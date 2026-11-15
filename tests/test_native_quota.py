import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.agent.tool_calling.quota import QuotaController, SqlQuotaStore, quota_context
from app.agent.tool_calling.runtime import run_turn
from app.config import get_settings
from app.nlu.schema import ConversationState
from app.persistence import Base, ModelQuotaLeaseRow, ModelQuotaRow
from tests.test_native_tool_calling import ScriptedClient, answer, tool


@pytest.fixture
def quota(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'quota.db').as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)
    now = [1_800_000_000.0]
    store = SqlQuotaStore(sessions, clock=lambda: now[0])
    cfg = get_settings()
    for field, value in {"native_window_quota_enabled": True, "native_faq_enabled": False,
                         "native_account_calls_per_window": 6, "native_global_calls_per_window": 20,
                         "native_quota_window_seconds": 14400, "native_global_cost_per_window_usd": None,
                         "agent_max_rounds": 2, "llm_max_retries": 0}.items():
        monkeypatch.setattr(cfg, field, value)
    yield store, cfg, now, sessions
    engine.dispose()


def used(sessions):
    with sessions() as db:
        return [row.used for row in db.scalars(select(ModelQuotaRow))]


def test_retried_provider_attempts_share_the_durable_quota(quota):
    from tests.test_advisor_resilience import ScopeSequence
    from tests.test_vehicle_fact_answers import planned
    store, cfg, _, sessions = quota
    result, _ = run(store, "Giá Evo?", ScopeSequence(TimeoutError(), TimeoutError(), planned()))
    assert result["verifier_pass"] and result["model_calls"] == 3
    assert used(sessions) == [3, 3]
    with sessions() as db:
        assert not list(db.scalars(select(ModelQuotaLeaseRow)))
        assert all(row.unknown_cost_requests == 3 for row in db.scalars(select(ModelQuotaRow)))


def test_transport_retry_never_bypasses_a_small_account_quota(quota, monkeypatch):
    from tests.test_advisor_resilience import ScopeSequence
    from tests.test_vehicle_fact_answers import planned
    store, cfg, _, sessions = quota
    monkeypatch.setattr(cfg, "native_account_calls_per_window", 2)
    result, _ = run(store, "Giá Evo?", ScopeSequence(TimeoutError(), TimeoutError(), planned()))
    assert result["model_calls"] == 2 and not result["verifier_pass"]
    assert used(sessions) == [2, 2]


def run(store, message, client, old=None, subject="customer-a"):
    token = quota_context.set(QuotaController(store, subject))
    try:
        return asyncio.run(run_turn(old or ConversationState(session_id="quota-test"), message, client=client))
    finally:
        quota_context.reset(token)


def test_reservation_charges_only_attempted_requests_and_refunds_unused(quota):
    store, cfg, _, sessions = quota
    reservation, _ = store.reserve("customer-a", cfg)
    assert reservation.remaining == 3
    assert reservation.consume()
    reservation.record_cost(None)
    reservation.close()
    assert used(sessions) == [1, 1]
    with sessions() as db:
        assert not list(db.scalars(select(ModelQuotaLeaseRow)))
        assert all(row.unknown_cost_requests == 1 for row in db.scalars(select(ModelQuotaRow)))


def test_shared_account_across_new_conversations_and_process_restart(quota):
    store, cfg, _, sessions = quota
    cfg.native_account_calls_per_window = 2
    lease, _ = store.reserve("same-account", cfg)
    assert lease.consume() and lease.consume()
    lease.close()
    restarted = SqlQuotaStore(sessions, clock=store.clock)
    denied, info = restarted.reserve("same-account", cfg)
    assert denied is None and info["limited"] and info["retry_after_seconds"] > 0
    other, _ = restarted.reserve("other-account", cfg)
    assert other is not None
    other.close()


def test_global_limit_applies_to_other_accounts(quota):
    store, cfg, _, _ = quota
    cfg.native_global_calls_per_window = 2
    lease, _ = store.reserve("a", cfg)
    lease.consume()
    lease.consume()
    lease.close()
    assert store.reserve("b", cfg)[0] is None


def test_expired_crash_reservation_is_recovered(quota):
    store, cfg, now, _ = quota
    cfg.native_account_calls_per_window = 2
    abandoned, _ = store.reserve("a", cfg)
    assert store.reserve("a", cfg)[0] is None
    now[0] += cfg.agent_turn_timeout + 61
    assert not abandoned.consume()
    recovered, _ = store.reserve("a", cfg)
    assert recovered is not None
    recovered.close()


def test_parallel_reservations_do_not_overspend(quota):
    store, cfg, _, _ = quota
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.reserve("one-account", cfg)[0], range(8)))
    leases = [lease for lease in results if lease]
    assert len(leases) == 2 and sum(lease.remaining for lease in leases) == 6
    for lease in leases:
        lease.close()


def test_last_reserved_call_is_for_answer_and_same_chat_recovers_after_window(quota):
    store, cfg, now, sessions = quota
    cfg.native_account_calls_per_window = 3
    client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})), answer("Đã tra cứu thông tin xe."))
    old = ConversationState(session_id="keep-conversation", total_model_calls=999)
    first, saved = run(store, "Thông tin Kyo", client, old)
    assert first["stop_reason"] == "completed" and used(sessions) == [3, 3]
    assert [options["allow_tools"] for _, _, options in client.requests] == [True, False]
    denied_client = ScriptedClient()
    denied, limited = run(store, "Trả góp bên mình thế nào?", denied_client, ConversationState.model_validate(saved))
    assert not denied_client.requests and denied["stop_reason"] == "window_limit"
    assert "không cần xóa hoặc reset" in denied["reply"] and denied["quota"]["resets_at"]
    now[0] += cfg.native_quota_window_seconds
    recovered, updated = run(store, "Tiếp tục câu trả góp", ScriptedClient(answer("Bạn muốn hỏi mẫu xe nào?")),
                             ConversationState.model_validate(limited))
    assert recovered["stop_reason"] == "completed"
    assert updated["session_id"] == "keep-conversation" and len(updated["history"]) == 6


def test_faq_and_confirmed_staff_handoff_work_without_model_when_limited(quota, monkeypatch):
    store, cfg, _, _ = quota
    cfg.native_account_calls_per_window = 2
    run(store, "Thông tin Kyo", ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})), answer("Đã tra cứu.")))
    _, limited = run(store, "Trả góp?", ScriptedClient())
    old = ConversationState.model_validate(limited)
    monkeypatch.setattr(cfg, "native_faq_enabled", True)
    faq_result, _ = run(store, "Bạn hỗ trợ những gì?", ScriptedClient(), old)
    assert faq_result["path"] == "faq" and faq_result["model_calls"] == 0
    proposed, pending = run(store, "Tôi muốn nhân viên hỗ trợ tiếp", ScriptedClient(), old)
    assert proposed["clarify"] and not proposed["needs_handoff"]
    confirmed, saved = run(store, "xác nhận", ScriptedClient(), ConversationState.model_validate(pending))
    assert confirmed["needs_handoff"] and confirmed["model_calls"] == 0
    assert saved["native_memory"]["pending_action"] is None


def test_provider_failure_is_charged_once(quota):
    store, _, _, sessions = quota
    result, _ = run(store, "Tư vấn", ScriptedClient(RuntimeError("network failed")))
    assert result["model_call_count"] == 2 and used(sessions) == [2, 2]


def test_optional_known_global_cost_cap_blocks_next_turn(quota):
    store, cfg, _, _ = quota
    cfg.native_global_cost_per_window_usd = 0.01
    lease, _ = store.reserve("a", cfg)
    lease.consume()
    lease.record_cost(0.02)
    lease.close()
    assert store.reserve("b", cfg)[0] is None


@pytest.mark.asyncio
async def test_http_guest_new_chat_does_not_reset_quota_and_handoff_persists(quota, monkeypatch):
    from httpx import ASGITransport, AsyncClient

    import app.agent.tool_calling.runtime as runtime
    import app.main as main
    import app.persistence as persistence

    store, cfg, _, sessions = quota
    monkeypatch.setattr(cfg, "native_account_calls_per_window", 3)
    monkeypatch.setattr(cfg, "agent_runtime", "native")
    monkeypatch.setattr(cfg, "app_env", "production")
    monkeypatch.setattr(cfg, "openai_api_key", "offline-placeholder")
    monkeypatch.setattr(cfg, "max_turns_per_session", 1)  # Native must not inherit legacy lifetime turn caps.
    monkeypatch.setattr(main, "SessionLocal", sessions)
    monkeypatch.setattr(persistence, "SessionLocal", sessions)
    monkeypatch.setattr(main, "SqlQuotaStore", lambda ignored: store)

    async def close():
        pass

    def create(cfg):
        client = ScriptedClient(answer(None, tool("get_vehicle", {"model": "Kyo"})), answer("Đã tra cứu thông tin xe."))
        client.close = close
        return client

    monkeypatch.setattr(runtime, "ModelClient", create)
    async with AsyncClient(transport=ASGITransport(app=main.app), base_url="http://test") as http:
        first = await http.post("/api/v1/chat", json={"message": "Tra Kyo"})
        assert first.status_code == 200, first.text
        assert any(s["url"] for s in first.json()["sources"])
        second = await http.post("/api/v1/chat", json={"message": "Trả góp?"})
        assert second.status_code == 200
        data = second.json()
        assert data["runtime"]["quota"]["limited"] and data["suggested_actions"]
        session_id = data["conversation_id"]
        headers = {"Authorization": "Bearer " + data["session_token"]}
        proposal = await http.post("/api/v1/chat", json={"conversation_id": session_id, "message": "Tôi muốn nhân viên hỗ trợ tiếp"}, headers=headers)
        assert proposal.status_code == 200 and not proposal.json()["needs_handoff"]
        confirmed = await http.post("/api/v1/chat", json={"conversation_id": session_id, "message": "xác nhận"}, headers=headers)
        assert confirmed.status_code == 200 and confirmed.json()["needs_handoff"]
        with sessions() as db:
            ticket = db.scalar(select(persistence.HandoffRow).where(persistence.HandoffRow.session_id == session_id))
            assert ticket is not None and "Trả góp" in ticket.summary
        assert used(sessions) == [3, 3]
        streamed = await http.post("/api/v1/chat/stream", json={"conversation_id": session_id, "message": "Tiếp tục tư vấn"}, headers=headers)
        assert streamed.status_code == 200 and '"limited": true' in streamed.text
        assert '"resets_at"' in streamed.text
