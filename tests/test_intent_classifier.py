"""REQ-05 provider-neutral classifier contract and fake behavior."""

import asyncio

import pytest
from pydantic import ValidationError

from app.graph import process
from app.nlu.classifier import (
    ClassifierOutputError,
    ClassifierUnavailableError,
    FakeIntentClassifier,
    IntentClassifier,
    UnavailableIntentClassifier,
)
from app.nlu.schema import Intent, IntentPrediction


def prediction(intent: Intent, confidence: float) -> IntentPrediction:
    remaining = round(1 - confidence, 8)
    probabilities = {intent: confidence}
    others = [item for item in Intent if item is not intent]
    if remaining:
        share = remaining / len(others)
        probabilities.update({item: share for item in others})
    return IntentPrediction(
        intent=intent,
        confidence=confidence,
        probabilities=probabilities,
    )


def test_classifier_protocol_and_fake_return_closed_probability_contract():
    fake = FakeIntentClassifier({"compare this": prediction(Intent.compare_vehicles, 0.82)})
    assert isinstance(fake, IntentClassifier)
    got = fake.classify("compare this", {"turn": 2})
    assert got.intent is Intent.compare_vehicles
    assert got.probabilities[Intent.compare_vehicles] == 0.82
    assert fake.calls[0][1] == {"turn": 2}


def test_fake_default_is_explicit_unclear_without_network():
    fake = FakeIntentClassifier()
    got = fake.classify("unmapped request")
    assert got.intent is Intent.unclear
    assert got.probabilities == {Intent.unclear: 1.0}
    assert len(fake.calls) == 1


def test_fake_can_raise_timeout_and_reject_invalid_output():
    fake = FakeIntentClassifier({"slow": TimeoutError("timeout"), "broken": {"intent": "made_up"}})
    with pytest.raises(TimeoutError):
        fake.classify("slow")
    with pytest.raises(ClassifierOutputError):
        fake.classify("broken")


@pytest.mark.parametrize(
    "payload",
    [
        {"intent": "made_up", "confidence": 1, "probabilities": {"made_up": 1}},
        {"intent": "unclear", "confidence": 0.5, "probabilities": {"unclear": 0.5}},
        {"intent": "unclear", "confidence": float("nan"), "probabilities": {"unclear": 1}},
        {"intent": "unclear", "confidence": 0.4, "probabilities": {"unclear": 0.4, "smalltalk": 0.4}},
        {"intent": "unclear", "confidence": 0, "probabilities": {}},
    ],
)
def test_intent_prediction_rejects_invalid_labels_scores_and_distributions(payload):
    with pytest.raises(ValidationError):
        IntentPrediction.model_validate(payload)


def test_unavailable_classifier_fails_closed():
    with pytest.raises(ClassifierUnavailableError):
        UnavailableIntentClassifier().classify("hello")


@pytest.mark.parametrize(
    ("text", "outcome"),
    [
        ("custom unclear", prediction(Intent.unclear, 1.0)),
        ("low confidence", prediction(Intent.smalltalk, 0.2)),
        ("timeout intent", TimeoutError("provider timeout")),
        ("invalid output", {"intent": "invalid", "confidence": 1, "probabilities": {"invalid": 1}}),
    ],
)
def test_unclear_low_confidence_timeout_and_invalid_output_ask_without_llm(monkeypatch, text, outcome):
    import app.graph as graph

    fake = FakeIntentClassifier({text: outcome})
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    monkeypatch.setattr(graph, "phrase", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("LLM called")))
    result, _ = asyncio.run(process(f"classifier-{text}", text))
    assert result["intent"] == "unclear"
    assert result["path"] == "jev_ask"
    assert result["used_tools"] == []
    assert fake.calls


@pytest.mark.parametrize(
    ("text", "intent", "expected"),
    [
        ("greet without rule match", Intent.smalltalk, "Xin chào!"),
        ("out of product scope", Intent.out_of_scope, "ngoài phạm vi"),
    ],
)
def test_smalltalk_and_out_of_scope_use_templates_without_llm(monkeypatch, text, intent, expected):
    import app.graph as graph

    monkeypatch.setattr(graph, "CLASSIFIER", FakeIntentClassifier({text: prediction(intent, 0.9)}))
    monkeypatch.setattr(graph, "phrase", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("LLM called")))
    result, _ = asyncio.run(process(f"template-{text}", text))
    assert result["intent"] == intent.value
    assert expected.casefold() in result["reply"].casefold()
    assert result["used_tools"] == []
    assert result["path"] == "jev_ask"


def test_deterministic_rule_bypasses_classifier(monkeypatch):
    import app.graph as graph

    fake = FakeIntentClassifier()
    monkeypatch.setattr(graph, "CLASSIFIER", fake)
    result, _ = asyncio.run(process("rule-no-classifier", "Xin chào"))
    assert result["intent"] == "smalltalk"
    assert fake.calls == []

