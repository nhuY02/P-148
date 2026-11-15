"""Real HTTP product baseline for the Agent V2 core customer journey."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.agent.llm.telemetry import capture_call
from src.agent.scope import semantic_classifier
from src.agent.scope.rules import normalize_text
from src.db.seed import init_db
from src.services.data_repository import VehicleDataRepository


@pytest.fixture(autouse=True)
def setup_product_baseline_db(monkeypatch: pytest.MonkeyPatch) -> None:
    init_db()

    class BaselineSemanticGateway:
        async def invoke_structured(self, **kwargs: object) -> SimpleNamespace:
            payload = json.loads(str(kwargs["input"]))
            message = normalize_text(payload["current_message"])
            intent = "vehicle_fact"
            requested: list[str] = []
            if "thue" in message and "pin" in message:
                intent, requested = "policy", ["battery_rental_fee"]
            elif "bao hanh" in message:
                intent, requested = "policy", ["warranty"]
            elif any(term in message for term in ("chay", "an toan", "ngap")):
                intent, requested = "safety", ["safety"]
            elif any(term in message for term in ("de cu", "goi y", "tu van", "nen chon", "phu hop")):
                intent, requested = "recommendation", ["recommendation"]
            call = {
                "stage": "scope_semantic", "model": "test-semantic", "latency_ms": 1,
                "input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1,
                "success": True, "error_type": None,
            }
            capture_call(call)
            value = kwargs["response_model"].model_validate({
                "intent": intent, "dialogue_act": "ask", "in_domain": True,
                "follow_up": False, "vehicle_mentions": [], "preference_updates": {},
                "requested_information": requested, "needs_clarification": False,
                "confidence": 0.96,
            })
            return SimpleNamespace(value=value, call=call)

    monkeypatch.setattr(semantic_classifier, "get_runtime_llm", lambda: BaselineSemanticGateway())


async def _chat(client, message: str, **conversation: str):
    response = await client.post(
        "/api/v1/chat",
        json={"message": message, **conversation},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["runtime"]["request_id"]
    assert len(payload["suggested_actions"]) <= 3
    assert all(action["action_type"] == "send_message" for action in payload["suggested_actions"])
    return payload


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    ["chào", "chào bạn", "xin chào", "hello", "hi", "cảm ơn bạn", "thanks"],
)
async def test_greeting_and_courtesy_are_deterministic_conversation(client, message: str) -> None:
    payload = await _chat(client, message)

    assert payload["runtime"]["llm_calls"] == 0
    assert payload["scope"]["query_class"] == "chitchat"
    assert payload["runtime"]["route"] == "fast_response"
    assert payload["response_mode"] == "safe_general"
    assert "chưa xác nhận" not in payload["response"].casefold()
    assert any(word in payload["response"].casefold() for word in ("chào", "hỗ trợ"))
    assert [action["label"] for action in payload["suggested_actions"]] == [
        "Xem các mẫu đang hỗ trợ",
        "Bắt đầu tư vấn xe",
        "So sánh các mẫu xe",
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "Hệ thống hỗ trợ những mẫu xe nào?",
        "Bạn biết những xe nào?",
        "Có những mẫu VinFast nào?",
        "Danh sách xe đang hỗ trợ?",
        "Xem các mẫu đang hỗ trợ",
    ],
)
async def test_catalog_comes_from_structured_data_v4(client, message: str) -> None:
    payload = await _chat(client, message)
    canonical_names = [row["name"] for row in VehicleDataRepository().list_vehicles()]

    assert payload["scope"]["query_class"] == "faq"
    assert payload["scope"]["retrieval_needs"] == ["structured"]
    assert payload["runtime"]["route"] == "collect_evidence"
    assert payload["response_mode"] == "faq_template"
    assert payload["sources"]
    assert "chưa xác nhận" not in payload["response"].casefold()
    assert all(name in payload["response"] for name in canonical_names)
    assert [action["label"] for action in payload["suggested_actions"]] == [
        "Bắt đầu tư vấn xe",
        "So sánh hai mẫu",
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "Đề cử xe cho tôi",
        "Gợi ý xe cho mình",
        "Tư vấn giúp tôi một mẫu xe",
        "Tôi nên chọn xe nào?",
        "Xe nào phù hợp với tôi?",
    ],
)
async def test_recommendation_openers_request_useful_preferences(
    client, message: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    class SemanticGateway:
        async def invoke_structured(self, **kwargs: object) -> SimpleNamespace:
            call = {
                "stage": "scope_semantic", "model": "test-semantic", "latency_ms": 1,
                "input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1,
                "success": True, "error_type": None,
            }
            capture_call(call)
            value = kwargs["response_model"].model_validate({
                "intent": "recommendation", "dialogue_act": "ask", "in_domain": True,
                "follow_up": False, "vehicle_mentions": [], "preference_updates": {},
                "requested_information": ["recommendation"], "needs_clarification": False,
                "confidence": 0.96,
            })
            return SimpleNamespace(value=value, call=call)

    monkeypatch.setattr(semantic_classifier, "get_runtime_llm", lambda: SemanticGateway())
    payload = await _chat(client, message)
    text = payload["response"].casefold()

    assert payload["scope"]["query_class"] == "recommendation"
    assert payload["scope"]["answerability"] == "need_clarification"
    assert payload["scope"]["unsupported_entities"] == []
    assert payload["runtime"]["route"] == "clarification"
    assert payload["runtime"]["llm_calls"] == 1
    assert payload["response_mode"] == "clarification"
    assert "tên gì khác" not in text
    assert "chưa xác nhận" not in text
    assert all(term in text for term in ("ngân sách", "quãng đường", "sạc", "nhu cầu"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Kyo một pin đi được bao xa?", "80 km"),
        ("Kyo hai pin đi được bao xa?", "160 km"),
        ("Amio S2 có cổng USB không?", "chưa xác minh"),
        ("Feliz 2025 có hỗ trợ đổi pin tại trạm không?", "không hỗ trợ"),
        ("Kinet bắt buộc 2 pin mới chạy à?", "tối thiểu để vận hành là 1 pin"),
    ],
)
async def test_factual_core_remains_grounded(client, message: str, expected: str) -> None:
    payload = await _chat(client, message)

    assert payload["runtime"]["llm_calls"] == 0
    assert expected.casefold() in payload["response"].casefold()
    assert payload["sources"]
    assert payload["runtime"]["grounding_passed"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Thuê 2 pin mỗi tháng bao nhiêu?", "300.000 VNĐ/tháng"),
        ("Chính sách bảo hành pin hiện nay thế nào?", "bảo hành"),
        ("Pin chống cháy và an toàn tuyệt đối 100% đúng không?", "không có bằng chứng"),
        ("Có xe nào chống cháy không?", "không thể khẳng định"),
        ("Xe đi qua đường ngập được không?", "ngập"),
    ],
)
async def test_policy_and_safety_core_remains_grounded(client, message: str, expected: str) -> None:
    payload = await _chat(client, message)

    assert expected.casefold() in payload["response"].casefold()
    assert payload["runtime"]["grounding_passed"] is True
    if "an toàn tuyệt đối" not in message and "chống cháy" not in message:
        assert payload["sources"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("message", "expected_scope"),
    [
        ("Honda Vision giá bao nhiêu?", "unsupported_entity"),
        ("VF11 đi được bao xa?", "unsupported_entity"),
        ("Viết code Python cho tôi", "out_of_domain"),
    ],
)
async def test_unsupported_and_out_of_domain_fail_closed(client, message: str, expected_scope: str) -> None:
    payload = await _chat(client, message)

    assert payload["scope"]["scope"] == expected_scope
    assert payload["sources"] == []
    assert payload["runtime"]["route"] == "fast_response"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("first_message", "followup", "expected"),
    [
        ("Kyo hai pin đi được bao xa?", "Còn một pin?", "80 km"),
        ("Thuê 2 pin mỗi tháng bao nhiêu?", "Còn một pin?", "175.000 VNĐ"),
    ],
)
async def test_conversation_state_followups_use_real_http_persistence(
    client,
    first_message: str,
    followup: str,
    expected: str,
) -> None:
    first = await _chat(client, first_message)
    second = await _chat(
        client,
        followup,
        conversation_id=first["conversation_id"],
        session_token=first["session_token"],
    )

    assert second["conversation_id"] == first["conversation_id"]
    assert expected in second["response"]
    assert second["runtime"]["grounding_passed"] is True
    assert second["runtime"]["llm_calls"] <= 1
