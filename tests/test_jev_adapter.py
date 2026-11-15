"""REQ-06 OpenRouter Jev adapter tests using only mocked HTTP."""

import httpx
import pytest
import asyncio

from app.config import Settings
from app.nlu.classifier import (
    ClassifierOutputError,
    ClassifierProviderError,
    ClassifierTimeoutError,
    ClassifierUnavailableError,
    FakeIntentClassifier,
    OpenRouterJevClassifier,
    UnavailableIntentClassifier,
    build_intent_classifier,
)
from app.nlu.schema import Intent, ResultSource


def api_answer(intent: Intent = Intent.recommend_vehicle, confidence: float = 0.81):
    other_intents = [item for item in Intent if item is not intent]
    score = (1 - 0.66) / len(other_intents)
    probabilities = {item.value: score for item in other_intents}
    probabilities[intent.value] = 0.66
    return {
        "answers": {
            "intent": {
                "type": "choice",
                "choice": intent.value,
                "confidence": confidence,
                "probabilities": probabilities,
            }
        },
        "model": "typesafe/jev-router",
        "usage": {"cost": 0.00001, "input_tokens": 10, "output_tokens": 2},
    }


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_openrouter_jev_posts_typed_choice_and_validates_distribution():
    observed = {}

    def handler(request):
        observed["url"] = str(request.url)
        observed["headers"] = request.headers
        observed["body"] = request.read()
        return httpx.Response(200, json=api_answer())

    client = make_client(handler)
    adapter = OpenRouterJevClassifier(
        api_key="test-secret", base_url="https://openrouter.ai", model="typesafe/jev-router", client=client
    )
    prediction = adapter.classify(
        "Tôi đang tìm xe phù hợp",
        {"slots": {"_last_intent": "recommend_vehicle", "budget_million": 99, "model": "Evo", "problem": "private"}, "last_models": ["Evo"]},
    )
    import json

    body = json.loads(observed["body"])
    assert observed["url"] == "https://openrouter.ai/api/alpha/decisions"
    assert observed["headers"]["authorization"] == "Bearer test-secret"
    assert body["model"] == "typesafe/jev-router"
    assert body["state"]["message"] == "Tôi đang tìm xe phù hợp"
    assert body["state"]["conversation_context"]["known_slots"] == {
        "_last_intent": "recommend_vehicle",
        "model": "Evo",
    }
    assert "budget_million" not in body["state"]["conversation_context"]["known_slots"]
    assert "problem" not in body["state"]["conversation_context"]["known_slots"]
    assert body["questions"]["intent"]["type"] == "choice"
    assert set(body["questions"]["intent"]["criteria"]) == {item.value for item in Intent}
    assert prediction.intent is Intent.recommend_vehicle
    assert prediction.confidence == 0.81
    assert prediction.probabilities[Intent.recommend_vehicle] == pytest.approx(0.66)
    assert adapter.source is ResultSource.jev
    client.close()


@pytest.mark.parametrize("status", [401, 402, 429, 500, 503])
def test_provider_http_errors_are_normalized_without_response_body(status):
    client = make_client(lambda request: httpx.Response(status, json={"error": {"message": "private provider details"}}))
    adapter = OpenRouterJevClassifier(api_key="secret", client=client)
    with pytest.raises(ClassifierProviderError) as error:
        adapter.classify("hello")
    assert str(status) in str(error.value)
    assert "private provider details" not in str(error.value)
    client.close()


def test_provider_timeout_is_normalized():
    def handler(request):
        raise httpx.ReadTimeout("timeout", request=request)

    client = make_client(handler)
    adapter = OpenRouterJevClassifier(api_key="secret", client=client)
    with pytest.raises(ClassifierTimeoutError):
        adapter.classify("hello")
    client.close()


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"answers": {"intent": {"type": "noul", "noul": 0.9}}},
        {"answers": {"intent": {"type": "choice", "choice": "unknown", "confidence": 1, "probabilities": {}}}},
        {"answers": {"intent": {"type": "choice", "choice": "unclear", "confidence": 0.4, "probabilities": {"unclear": 1}}}},
    ],
)
def test_invalid_or_incomplete_provider_payload_is_rejected(body):
    client = make_client(lambda request: httpx.Response(200, json=body))
    adapter = OpenRouterJevClassifier(api_key="secret", client=client)
    with pytest.raises(ClassifierOutputError):
        adapter.classify("hello")
    client.close()


def test_non_json_provider_response_is_rejected():
    client = make_client(lambda request: httpx.Response(200, text="not-json"))
    adapter = OpenRouterJevClassifier(api_key="secret", client=client)
    with pytest.raises(ClassifierOutputError):
        adapter.classify("hello")
    client.close()


def test_build_classifier_selects_safe_unavailable_or_configured_jev():
    settings = Settings(_env_file=None, TYPESAFE_API_KEY="", TYPESAFE_API_URL="https://openrouter.ai")
    assert isinstance(build_intent_classifier(settings), UnavailableIntentClassifier)
    settings = Settings(
        _env_file=None,
        TYPESAFE_API_KEY="test-secret",
        TYPESAFE_API_URL="https://openrouter.ai",
        TYPESAFE_MODEL_NAME="typesafe/jev-router",
    )
    adapter = build_intent_classifier(settings)
    assert isinstance(adapter, OpenRouterJevClassifier)
    adapter.close()


def test_graph_uses_configured_jev_for_unmatched_text_without_real_http(monkeypatch):
    import app.graph as graph

    body = api_answer(Intent.smalltalk, confidence=0.95)
    client = make_client(lambda request: httpx.Response(200, json=body))
    adapter = OpenRouterJevClassifier(api_key="test-secret", client=client)
    monkeypatch.setattr(graph, "CLASSIFIER", adapter)
    result, _ = asyncio.run(process_jev_text("Jev nhận diện lời chào", "Một câu chào mới"))
    assert result["intent"] == Intent.smalltalk.value
    assert result["source"] is ResultSource.jev
    assert result["path"] == "jev_ask"
    assert result["used_tools"] == []
    client.close()


async def process_jev_text(session_id: str, message: str):
    from app.graph import process

    return await process(session_id, message)

