"""HTTP acceptance for context-aware semantic advice and persisted profile state."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from src.agent.llm.telemetry import capture_call
from src.agent.scope import semantic_classifier
from src.db.seed import init_db
from src.db.session import SessionLocal
from src.models.conversation import Conversation


def _call(stage: str) -> dict[str, object]:
    return {
        "stage": stage,
        "model": "test-semantic",
        "latency_ms": 1,
        "input_tokens": 1,
        "cached_input_tokens": 0,
        "output_tokens": 1,
        "success": True,
        "error_type": None,
    }


def _frame(message: str) -> dict[str, object]:
    folded = message.casefold()
    base: dict[str, object] = {
        "intent": "recommendation",
        "dialogue_act": "provide_preference",
        "in_domain": True,
        "follow_up": True,
        "vehicle_mentions": [],
        "preference_updates": {},
        "requested_information": [],
        "needs_clarification": False,
        "confidence": 0.96,
    }
    if "cung cấp ngân sách" in folded:
        base.update(dialogue_act="ask_guidance", requested_information=["budget_guidance"])
    elif "tham chiếu" in folded:
        base.update(intent="vehicle_fact", dialogue_act="ask", requested_information=["range"])
    elif "nóng lạ" in folded:
        base.update(intent="safety", dialogue_act="ask", requested_information=["overheating"])
    elif "gói thuê" in folded:
        # Deliberately inconsistent top-level intent proves that the strict
        # normalized subject, not provider product knowledge, plans retrieval.
        base.update(intent="vehicle_fact", dialogue_act="ask", requested_information=["battery_rental_fee"])
    elif "đặt kyo" in folded:
        base.update(intent="comparison", dialogue_act="ask", requested_information=["comparison_dimensions"])
    elif "giờ đề cử" in folded:
        base.update(dialogue_act="provide_preference", requested_information=["recommendation"])
    elif any(phrase in folded for phrase in ("tư vấn xe", "đề cử xe")):
        base.update(dialogue_act="ask", follow_up=False, requested_information=["recommendation"])
    elif "25 triệu" in folded:
        base["preference_updates"] = {"budget_vnd": 25_000_000, "budget_raw": "25 triệu"}
    elif "25tr" in folded:
        base["preference_updates"] = {"budget_vnd": 25_000_000, "budget_raw": "25tr"}
    elif "24 triệu" in folded:
        base["preference_updates"] = {"budget_vnd": 24_000_000, "budget_raw": "24 triệu"}
    elif "30 triệu" in folded:
        base.update(dialogue_act="correct_previous")
        base["preference_updates"] = {"budget_vnd": 30_000_000, "budget_raw": "30 triệu"}
    elif "30 km" in folded:
        base["preference_updates"] = {"daily_km": 30, "daily_km_raw": "30 km"}
    elif "20 km" in folded:
        base["preference_updates"] = {"daily_km": 20, "daily_km_raw": "20 km"}
    elif "ba chục cây" in folded:
        base["preference_updates"] = {"daily_km": 30, "daily_km_raw": "ba chục cây"}
    elif "không tiện sạc" in folded or "cắm sạc hơi bất tiện" in folded:
        raw = "không tiện sạc" if "không tiện sạc" in folded else "cắm sạc hơi bất tiện"
        base["preference_updates"] = {"charging_access": False, "charging_access_raw": raw}
    elif "đi làm" in folded:
        base["preference_updates"] = {
            "purpose": "commute_passenger",
            "purpose_raw": message,
            "priorities": ["passenger_use"],
            "priorities_raw": message,
        }
    else:
        base.update(dialogue_act="ask", requested_information=["recommendation"])
    return base


@pytest.fixture(autouse=True)
def semantic_gateway(monkeypatch: pytest.MonkeyPatch) -> None:
    init_db()

    class FakeGateway:
        async def invoke_structured(self, **kwargs: object) -> SimpleNamespace:
            stage = str(kwargs["stage"])
            call = _call(stage)
            capture_call(call)
            model = kwargs["response_model"]
            if stage == "scope_semantic":
                message = json.loads(str(kwargs["input"]))["current_message"]
                value = model.model_validate(_frame(message))
            else:
                payload = json.loads(str(kwargs["input"]))
                evidence_ids = [row["evidence_id"] for row in payload["EvidenceBundle"]["items"]]
                value = model.model_validate(
                    {"intent": "recommend", "evidence_ids": evidence_ids, "caveat_mode": "none"}
                )
            return SimpleNamespace(value=value, call=call)

    monkeypatch.setattr(semantic_classifier, "get_runtime_llm", lambda: FakeGateway())
    monkeypatch.setattr("src.agent.llm.gateway.get_runtime_llm", lambda: FakeGateway())


async def _chat(client, message: str, previous: dict[str, str] | None = None) -> dict:
    conversation = previous or {}
    response = await client.post("/api/v1/chat", json={"message": message, **conversation})
    assert response.status_code == 200
    payload = response.json()
    assert payload["runtime"]["llm_calls"] <= 2
    return payload


def _conversation(payload: dict) -> dict[str, str]:
    return {"conversation_id": payload["conversation_id"], "session_token": payload["session_token"]}


def _advisor(conversation_id: str) -> dict:
    with SessionLocal() as session:
        row = session.scalar(select(Conversation).where(Conversation.id == conversation_id))
        assert row is not None
        return row.state_json["context"]["customer_profile"]["advisor"]


@pytest.mark.asyncio
async def test_flow_a_collects_preferences_and_executes_grounded_recommendation(client) -> None:
    first = await _chat(client, "Tư vấn xe giúp tôi")
    conversation = _conversation(first)
    assert first["runtime"]["llm_calls"] == 1
    assert all(term in first["response"].casefold() for term in ("ngân sách", "quãng đường"))

    await _chat(client, "ngân sách của tôi khoảng 25 triệu", conversation)
    await _chat(client, "mỗi ngày tầm 30 km", conversation)
    await _chat(client, "nhà tôi không tiện sạc", conversation)
    await _chat(client, "chủ yếu đi làm và đôi lúc chở người", conversation)
    final = await _chat(client, "vậy mẫu nào hợp nhất?", conversation)

    advisor = _advisor(first["conversation_id"])
    assert advisor["budget_vnd"] == 25_000_000
    assert advisor["daily_km"] == 30
    assert advisor["charging_access"] is False
    assert advisor["purpose"] == "commute_passenger"
    assert advisor["provenance"]["budget_vnd"] == "user_provided"
    assert final["scope"]["retrieval_needs"] == ["tool"]
    assert final["response_mode"] == "grounded_generation"
    assert final["runtime"]["grounding_passed"] is True
    assert final["sources"]
    assert "Lựa chọn #1" in final["response"]


@pytest.mark.asyncio
async def test_flow_b_budget_guidance_is_useful_without_fact_retrieval(client) -> None:
    payload = await _chat(client, "Tôi nên cung cấp ngân sách thế nào để được tư vấn xe?")
    assert payload["scope"]["scope"] == "common_domain"
    assert payload["scope"]["query_class"] == "recommendation"
    assert payload["scope"]["retrieval_needs"] == []
    assert "mức chi tối đa" in payload["response"].casefold()


@pytest.mark.asyncio
async def test_flow_c_unseen_colloquial_slots_are_locally_validated(client) -> None:
    first = await _chat(client, "Đề cử xe cho tôi")
    conversation = _conversation(first)
    await _chat(client, "mình chỉ chi tối đa khoảng 25tr thôi", conversation)
    await _chat(client, "mỗi ngày mình chạy loanh quanh ba chục cây", conversation)
    advisor = _advisor(first["conversation_id"])
    assert advisor["budget_vnd"] == 25_000_000
    assert advisor["daily_km"] == 30


@pytest.mark.asyncio
async def test_flow_d_user_correction_replaces_prior_budget(client) -> None:
    first = await _chat(client, "Tư vấn xe giúp tôi")
    conversation = _conversation(first)
    await _chat(client, "ngân sách 25 triệu", conversation)
    await _chat(client, "à không, tối đa 30 triệu", conversation)
    assert _advisor(first["conversation_id"])["budget_vnd"] == 30_000_000


@pytest.mark.asyncio
async def test_flow_e_fact_after_advisor_context_stays_data_v4_grounded(client) -> None:
    first = await _chat(client, "Tư vấn xe giúp tôi")
    conversation = _conversation(first)
    await _chat(client, "ngân sách của tôi khoảng 25 triệu", conversation)
    factual = await _chat(client, "Kyo hai pin đi được bao xa?", conversation)
    assert "160 km" in factual["response"]
    assert factual["scope"]["query_class"] == "vehicle_fact"
    assert factual["runtime"]["llm_calls"] == 0
    assert factual["runtime"]["grounding_passed"] is True
    assert factual["sources"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("message", "intent", "expected"),
    [
        ("Kyo bản hai pin chạy tham chiếu được chừng nào?", "vehicle_fact", "160 km"),
        ("pin báo nóng lạ thì mình nên xử lý ra sao?", "safety", "an toàn"),
        ("gói thuê một viên pin tính theo tháng thế nào?", "policy", "175.000"),
        ("đặt Kyo cạnh Viper thì khác nhau điểm nào?", "comparison", "tiêu chí"),
    ],
)
async def test_semantic_subject_drives_evidence_or_useful_clarification(
    client,
    message: str,
    intent: str,
    expected: str,
) -> None:
    payload = await _chat(client, message)
    assert payload["scope"]["query_class"] == intent
    assert expected.casefold() in payload["response"].casefold()
    assert "chưa xác nhận được thông tin này" not in payload["response"].casefold()
    assert payload["runtime"]["grounding_passed"] is True


@pytest.mark.asyncio
async def test_explicit_fact_clears_prior_semantic_preference_subject(client) -> None:
    first = await _chat(client, "ở trọ nên cắm sạc hơi bất tiện")
    factual = await _chat(
        client,
        "Feliz 2025 có đổi pin tại trạm không?",
        _conversation(first),
    )
    assert factual["scope"]["query_class"] == "policy"
    assert "không hỗ trợ" in factual["response"].casefold()
    assert factual["sources"]
    assert factual["runtime"]["grounding_passed"] is True


@pytest.mark.asyncio
async def test_catalog_listing_does_not_pollute_next_advisor_turn(client) -> None:
    greeting = await _chat(client, "chào bạn")
    conversation = _conversation(greeting)
    catalog = await _chat(client, "Hệ thống hỗ trợ những mẫu xe nào?", conversation)
    assert catalog["sources"]

    guidance = await _chat(
        client,
        "Tôi cần cung cấp thông tin gì để được tư vấn xe trong danh mục hỗ trợ?",
        conversation,
    )
    assert guidance["scope"]["query_class"] == "recommendation"
    assert guidance["scope"]["scope"] == "common_domain"
    assert guidance["scope"]["retrieval_needs"] == []
    assert "chưa có đủ bằng chứng" not in guidance["response"].casefold()
    assert any(term in guidance["response"].casefold() for term in ("ngân sách", "mức chi"))


@pytest.mark.asyncio
async def test_explicit_recommendation_subject_wins_over_inconsistent_dialogue_act(client) -> None:
    first = await _chat(client, "tìm xe cho mình nhé")
    conversation = _conversation(first)
    await _chat(client, "khoảng 24 triệu", conversation)
    daily_distance = await _chat(client, "mỗi ngày 20 km", conversation)
    assert daily_distance["scope"]["retrieval_needs"] == []
    final = await _chat(client, "giờ đề cử giúp mình", conversation)
    assert final["scope"]["retrieval_needs"] == ["tool"]
    assert final["response_mode"] == "grounded_generation"
    assert final["sources"]
