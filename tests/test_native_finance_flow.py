"""Real lead persistence for both finance paths, with scripted model decisions."""
import asyncio
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agent.tool_calling.finance import FinanceActor, finance_actor, prepare_options
from app.agent.tool_calling.registry import build_registry
from app.agent.tool_calling.tool_executor import ToolExecutor
from app.api.leads_routes import LeadCreateBody, create_lead_record
from app.config import get_settings
from app.nlu.schema import ConversationState
from app.persistence import Base, LeadRow, UserRow
from tests.test_native_tool_calling import ScriptedClient, answer, run, tool

ARGS = {"kind": "installment", "model_name": "Amio", "down_payment_vnd": 8_000_000,
        "months": 12, "annual_interest_rate_percent": 12, "customer_name": "Khách thử nghiệm",
        "customer_phone": "0901234567", "occupation": "Nhân viên", "monthly_income_vnd": 10_000_000}


@pytest.fixture
def finance_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as db:
        for key, role in (("buyer", "customer"), ("other", "customer"), ("staff", "staff")):
            db.add(UserRow(id=key, email=key + "@example.test", hashed_password="not-used",
                           full_name="Synthetic " + key, role=role, is_active=True))
    from app.api import notifications_routes
    notify = AsyncMock()
    monkeypatch.setattr(notifications_routes.manager, "send_to_user", notify)
    token = finance_actor.set(FinanceActor("buyer", factory))
    yield factory, notify
    finance_actor.reset(token)
    engine.dispose()


def count(factory):
    with factory() as db:
        return len(db.scalars(select(LeadRow)).all())


def proposal(args=None, old=None):
    return run(ScriptedClient(answer(None, tool("create_finance_request", args or ARGS))),
               "Nhờ AI lập yêu cầu trả góp với thông tin tôi đã cung cấp", old=old)


def test_options_prefill_and_simulation_do_not_need_policy(finance_db):
    factory, _ = finance_db
    client = ScriptedClient(answer(None, tool("prepare_finance_options", {
        "model_name": "Amio", "down_payment_vnd": 8_000_000, "months": 12})),
        answer("Bạn có thể tự điền biểu mẫu hoặc nhờ AI hỗ trợ. Bạn muốn dùng lãi suất giả định nào để mô phỏng?"))
    result, state = run(client, "Ước tính cho Amio, trả trước 8 triệu, vay 12 tháng")
    assert result["verifier_pass"]
    assert [a["action_type"] for a in result["suggested_actions"]] == ["open_url", "send_message"]
    params = parse_qs(urlsplit(result["suggested_actions"][0]["href"]).query)
    assert params["down"] == ["8000000.0"] and params["months"] == ["12"]
    assert params["vehicle"] == ["vinfast-amio"] and "rate" not in params
    assert params["requestKey"] == [state["native_memory"]["finance_draft"]["request_key"]]
    assert "customer_phone" not in params and count(factory) == 0
    simulated = prepare_options(model_name="Amio", down_payment_vnd=8_000_000, months=12, annual_interest_rate_percent=0)
    assert simulated["simulation"]["monthly_payment_vnd"] == 300_000
    assert simulated["simulation"]["not_a_credit_offer"]


def test_propose_confirm_creates_one_real_staff_lead_without_model(finance_db):
    factory, notify = finance_db
    result, state = proposal()
    assert result["stop_reason"] == "finance_action" and result["model_calls"] == 2
    assert "Chưa tạo đơn" in result["reply"] and "0901234567" in result["reply"]
    assert count(factory) == 0
    confirmed, new = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    assert confirmed["model_calls"] == 0 and "chờ nhân viên" in confirmed["reply"]
    assert count(factory) == 1 and notify.await_count == 1
    assert new["native_memory"]["pending_action"] is None
    with factory() as db:
        lead = db.scalars(select(LeadRow)).one()
        assert lead.user_id == "buyer" and lead.status == "pending_review"
        assert lead.kind == "installment" and lead.months == 12 and lead.amount_vnd == 8_000_000
        assert lead.estimated_monthly_payment_vnd > 300_000
        assert "0901234567" in lead.conversation_summary
    # Retry against the same persisted pending state (e.g. lost network response).
    run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    assert count(factory) == 1 and notify.await_count == 1


def test_model_connection_retry_does_not_create_or_duplicate_finance_lead(finance_db):
    import httpx

    factory, notify = finance_db
    client = ScriptedClient(httpx.ConnectError("synthetic connection failure"),
                            answer(None, tool("create_finance_request", ARGS)))
    result, state = run(client, "Nhờ AI lập yêu cầu trả góp với thông tin tôi đã cung cấp")
    assert result["stop_reason"] == "finance_action" and result["transport_retry_count"] == 1
    assert count(factory) == 0 and notify.await_count == 0
    for _ in range(2):
        confirmed, _ = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
        assert confirmed["model_calls"] == 0
    assert count(factory) == 1 and notify.await_count == 1


def test_cancel_never_creates_lead(finance_db):
    factory, _ = finance_db
    _, state = proposal()
    result, new = run(ScriptedClient(), "hủy", ConversationState.model_validate(state))
    assert count(factory) == 0 and new["native_memory"]["pending_action"] is None
    assert "hủy" in result["reply"]


def test_deposit_uses_same_queue_without_interest_or_income(finance_db):
    factory, _ = finance_db
    args = {"kind": "deposit", "model_name": "Amio", "deposit_amount_vnd": 1_000_000,
            "customer_name": "Khách thử nghiệm", "customer_phone": "0901234567"}
    first, state = proposal(args)
    assert "chưa thu tiền" in first["reply"]
    run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    with factory() as db:
        lead = db.scalars(select(LeadRow)).one()
        assert lead.kind == "deposit" and lead.status == "pending_review" and lead.amount_vnd == 1_000_000


def test_form_then_ai_confirmation_reuses_same_lead(finance_db):
    factory, notify = finance_db
    _, state = proposal()
    key = state["native_memory"]["pending_action"]["request_key"]
    body = LeadCreateBody(kind="installment", vehicle_id="vinfast-amio", customer_name=ARGS["customer_name"],
                          customer_phone=ARGS["customer_phone"], amount_vnd=8_000_000, months=12, request_key=key)
    with factory() as db:
        first = asyncio.run(create_lead_record(body, db.get(UserRow, "buyer"), db))
    result, _ = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    assert first["lead_id"] in result["reply"]
    assert count(factory) == 1 and notify.await_count == 1


def test_same_request_key_is_scoped_to_account(finance_db):
    factory, _ = finance_db
    body = LeadCreateBody(kind="deposit", vehicle_id="vinfast-amio", customer_name="Synthetic Buyer",
                          customer_phone="0901234567", amount_vnd=1_000_000, request_key="shared")
    with factory() as db:
        first = asyncio.run(create_lead_record(body, db.get(UserRow, "buyer"), db))
        second = asyncio.run(create_lead_record(body, db.get(UserRow, "other"), db))
    assert first["lead_id"] != second["lead_id"] and count(factory) == 2


def test_cli_or_guest_cannot_claim_success_or_write(finance_db):
    factory, _ = finance_db
    _, state = proposal()
    token = finance_actor.set(None)
    try:
        result, new = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    finally:
        finance_actor.reset(token)
    assert "Đăng nhập" in result["reply"] and "Đã ghi nhận" not in result["reply"]
    assert count(factory) == 0 and new["native_memory"]["pending_action"]


def test_price_change_requires_review_again(finance_db, monkeypatch):
    factory, _ = finance_db
    _, state = proposal()
    from app.agent.tool_calling import finance
    original = finance.prepare_options
    def changed(**args):
        data = original(**args)
        data["finance_draft"]["vehicle_price_vnd"] += 1_000_000
        return data
    monkeypatch.setattr(finance, "prepare_options", changed)
    result, _ = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(state))
    assert "đã thay đổi" in result["reply"] and count(factory) == 0


def test_pending_request_survives_actual_redacted_session_persistence(finance_db, monkeypatch):
    from app import persistence
    factory, _ = finance_db
    monkeypatch.setattr(persistence, "SessionLocal", factory)
    metrics, state = proposal()
    persistence.save_turn(state["session_id"], state, "Số điện thoại 0901234567", metrics["reply"], metrics, owner_id="buyer")
    saved = persistence.get_session(state["session_id"])
    assert "0901234567" not in str(saved["history"])
    assert saved["native_memory"]["pending_action"]["arguments"]["customer_phone"] == "0901234567"
    result, _ = run(ScriptedClient(), "xác nhận", ConversationState.model_validate(saved))
    assert "Đã ghi nhận" in result["reply"] and count(factory) == 1


def test_contact_is_preserved_between_collection_turns_without_putting_it_in_url(finance_db):
    from app.persistence import redact_state
    client = ScriptedClient(answer(None, tool("prepare_finance_options", {
        "model_name": "Amio", "customer_name": "Khách thử nghiệm", "customer_phone": "0901234567"})),
        answer("Mình đã ghi nhận thông tin liên hệ. Anh muốn trả trước bao nhiêu?"))
    result, state = run(client, "Nhờ AI lập đơn; tên Khách thử nghiệm, điện thoại 0901234567")
    saved = redact_state(state)
    assert saved["native_memory"]["finance_contact"]["customer_phone"] == "0901234567"
    assert "0901234567" not in result["suggested_actions"][0]["href"]
    remaining = {k: v for k, v in ARGS.items() if k not in {"customer_name", "customer_phone"}}
    proposed, new = proposal(remaining, ConversationState.model_validate(saved))
    assert "0901234567" in proposed["reply"] and new["native_memory"]["pending_action"]


def test_options_merge_draft_without_losing_customer_values():
    old = ConversationState(session_id="draft", native_memory={"finance_draft": {
        "model_name": "Amio", "kind": "installment", "down_payment_vnd": 8_000_000, "months": 12}})
    executor = ToolExecutor(build_registry(), get_settings(), old, "Lãi suất giả định 12%")
    output = asyncio.run(executor.execute(tool("prepare_finance_options", {"annual_interest_rate_percent": 12}), remaining=10))
    assert output["status"] == "ok"
    assert executor.finance_draft["down_payment_vnd"] == 8_000_000 and executor.finance_draft["months"] == 12


def test_login_can_keep_guest_draft_only_with_valid_guest_proof(finance_db, monkeypatch):
    from datetime import UTC, datetime, timedelta

    import jwt
    from fastapi import HTTPException

    from app import main
    from app.persistence import ConversationRow

    factory, _ = finance_db
    monkeypatch.setattr(main, "SessionLocal", factory)
    with factory.begin() as db:
        db.add(ConversationRow(id="guest-finance", owner_id="guest-test", status="active"))
    payload = {"sub": "guest-test", "typ": "guest", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    signed = jwt.encode(payload, get_settings().jwt_secret_key, algorithm="HS256")
    for token in (None, "invalid", jwt.encode({**payload, "sub": "guest-other"}, get_settings().jwt_secret_key, algorithm="HS256")):
        with pytest.raises(HTTPException):
            main._require_session_owner("guest-finance", "buyer", token)
    with pytest.raises(HTTPException):
        main._require_session_owner("guest-finance", "staff", signed)
    main._require_session_owner("guest-finance", "buyer", signed)
    with factory() as db:
        assert db.get(ConversationRow, "guest-finance").owner_id == "buyer"
    for caller in ("guest-test", "other"):
        with pytest.raises(HTTPException):
            main._require_session_owner("guest-finance", caller, signed)


@pytest.mark.parametrize("field,value", [("customer_phone", "abc"), ("down_payment_vnd", 12_000_000),
                                         ("annual_interest_rate_percent", None), ("occupation", None)])
def test_incomplete_or_invalid_request_cannot_create_pending_or_lead(field, value, finance_db):
    factory, _ = finance_db
    args = {**ARGS, field: value}
    executor = ToolExecutor(build_registry(), get_settings(), ConversationState(session_id="bad"), "nhờ AI")
    result = asyncio.run(executor.execute(tool("create_finance_request", args), remaining=10))
    assert result["status"] == "invalid_arguments" and executor.pending is None and count(factory) == 0
