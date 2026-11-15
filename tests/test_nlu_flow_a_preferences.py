import asyncio
import uuid

from app.nlu.classifier import FakeIntentClassifier
from app.nlu.schema import Intent, IntentPrediction, UserType, UserTypePrediction
from app.nlu.rules import route
from app.nlu.slots import compute_mask, detect_complaint, extract_slots
from app.tools.catalog import search_vehicles


def test_soft_preferences_are_extracted_without_changing_recommendation_mask():
    slots = extract_slots("Tư vấn vài mẫu xe điện nữ tính, nhẹ và dễ dắt")
    assert slots.preferences == ["feminine", "lightweight", "easy_to_handle"]
    assert compute_mask(slots) & 0b0111 == 0
    assert compute_mask(slots) == 8  # MUAXE only; preferences add no recommendation bit.


def test_catalog_ranks_supported_preferences_by_published_specs():
    result = search_vehicles(limit=3, preferences=["lightweight"])
    weights = [row["vehicle_weight_kg"] for row in result["vehicles"]]
    assert all(isinstance(weight, (int, float)) for weight in weights)
    assert weights == sorted(weights)
    assert result["preferences_unranked"] == []


def test_soft_preference_request_searches_without_required_bitmask(monkeypatch):
    import app.graph as graph

    monkeypatch.setattr(graph, "CLASSIFIER", FakeIntentClassifier())
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    result, state = asyncio.run(graph.process(str(uuid.uuid4()), "Tư vấn vài mẫu xe điện nữ tính"))

    assert result["intent"] == "recommend_vehicle"
    assert result["used_tools"] == ["search_vehicles"]
    assert state["slots"]["preferences"] == ["feminine"]
    assert state["slots"]["_mask"] == 8
    assert "chưa có nhãn đã xác minh" in result["reply"]


def test_recommendation_asks_one_slot_then_suggests_after_two_asks(monkeypatch):
    import app.graph as graph

    fake = FakeIntentClassifier(user_type_outcomes={
        "đi học": UserTypePrediction(
            user_type=UserType.HSSV, confidence=1,
            probabilities={"HSSV": 1, "NGUOI_DI_LAM": 0, "SHIPPER": 0, "unclear": 0},
        )
    })
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    session_id = str(uuid.uuid4())
    first, state = asyncio.run(graph.process(session_id, "Xe nào phù hợp?"))
    second, state = asyncio.run(graph.process(session_id, "đi học", state))
    third, state = asyncio.run(graph.process(session_id, "cứ gợi ý đi", state))

    assert "chủ yếu dùng xe" in first["reply"]
    assert "ngân sách mua xe" in second["reply"].casefold()
    assert third["used_tools"] == ["search_vehicles"]
    assert "tạm giả định" in third["reply"]


def test_classifier_can_override_a_rule_candidate(monkeypatch):
    import app.graph as graph

    prediction = IntentPrediction(
        intent=Intent.smalltalk, confidence=1,
        probabilities={intent: float(intent == Intent.smalltalk) for intent in Intent},
    )
    classifier = FakeIntentClassifier({"Thông tin xe Evo": prediction})
    monkeypatch.setattr(graph, "CLASSIFIER", classifier)
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    result, _ = asyncio.run(graph.process(str(uuid.uuid4()), "Thông tin xe Evo"))

    assert result["intent"] == "smalltalk"
    assert classifier.calls[0][1]["rule_hint"]["intent"] == "vehicle_info"


def test_gpt_fallback_few_shots_are_selected_by_embedding_similarity(monkeypatch):
    import app.nlu.intent_llm as intent_llm
    from src.rag.embeddings import embedding_service

    cases = [
        ("Tôi muốn mua xe", {"intent": "recommend_vehicle"}),
        ("Xin chào bạn", {"intent": "smalltalk"}),
    ]
    monkeypatch.setattr(intent_llm, "_few_shot_cases", lambda: cases)
    monkeypatch.setattr(intent_llm, "_few_shot_vectors", lambda: __import__("numpy").array([[1.0, 0.0], [0.0, 1.0]]))
    monkeypatch.setattr(embedding_service, "get_embedding", lambda _text: [0.0, 1.0])

    assert intent_llm._closest_examples("chào") == [cases[1], cases[0]]


def test_water_usage_question_is_vehicle_info_not_a_vehicle_complaint(monkeypatch):
    import app.graph as graph

    message = "Amio lội nước sâu được tối đa bao nhiêu cm?"
    assert not detect_complaint(message)
    result = route(message)
    assert result.intent == Intent.vehicle_info
    assert result.reason == "rag_safety"
    monkeypatch.setattr(graph, "CLASSIFIER", FakeIntentClassifier())
    monkeypatch.setattr(graph, "phrase", lambda *_args, **_kwargs: (None, {"input_tokens": 0, "output_tokens": 0}))
    response, _ = asyncio.run(graph.process(str(uuid.uuid4()), message))
    assert "chưa có mức độ sâu ngập an toàn" in response["reply"]
    assert "chuyển câu hỏi này đến nhân viên" in response["reply"]
