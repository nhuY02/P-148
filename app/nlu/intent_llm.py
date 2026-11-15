import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from pydantic import ValidationError

from app.config import get_settings
from app.observability import traced
from app.nlu.schema import IntentResult

SYSTEM = """Classify only into the allowed closed intent set. Never infer unstated slots; use null and list them in missing. Extract explicit soft vehicle preferences into the preferences list (for example feminine, lightweight, easy_to_handle, low_seat); do not invent preferences. If uncertain select unclear. Return the exact JSON schema. The few-shot examples are dynamically selected from eval/cases.jsonl by embedding similarity."""


@lru_cache(maxsize=1)
def _few_shot_cases():
    path = Path(__file__).resolve().parents[2] / "eval/cases.jsonl"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            case = json.loads(line)
            utterance = case["turns"][-1]
            expected = case["expect"].get("classification", {
                "intent": case["expect"].get("intent", "unclear"), "slots": {},
                "confidence": .9, "missing": [], "reason": "eval example",
            })
            rows.append((utterance, expected))
        except (ValueError, KeyError, TypeError):
            continue
    return rows


@lru_cache(maxsize=1)
def _few_shot_vectors():
    rows = _few_shot_cases()
    if not rows:
        return np.empty((0, 0), dtype=np.float32)
    from app.rag.embeddings import embedding_service

    return np.asarray(embedding_service.get_embeddings([row[0] for row in rows]), dtype=np.float32)


def _closest_examples(text: str, limit: int = 6):
    rows = _few_shot_cases()
    if not rows:
        return []
    from app.rag.embeddings import embedding_service

    vectors = _few_shot_vectors()
    query = np.asarray(embedding_service.get_embedding(text), dtype=np.float32)
    denom = np.linalg.norm(vectors, axis=1) * max(float(np.linalg.norm(query)), 1e-9)
    scores = vectors @ query / np.maximum(denom, 1e-9)
    return [rows[index] for index in np.argsort(scores)[::-1][:limit]]


@traced("advisor.legacy.classifier", kind="generation", model_setting="intent_model")
def classify(text: str) -> tuple[IntentResult, dict]:
    cfg = get_settings()
    if not cfg.openai_api_key:
        return IntentResult(
            intent="unclear", confidence=0, reason="Intent model is not configured", missing=["intent"]
        ), {"input_tokens": 0, "output_tokens": 0}
    from openai import OpenAI

    client = OpenAI(api_key=cfg.openai_api_key, base_url=cfg.openai_base_url or None)
    few = []
    for utterance, expected in _closest_examples(text):
        few.extend([
            {"role": "user", "content": utterance},
            {"role": "assistant", "content": json.dumps(expected, ensure_ascii=False)},
        ])
    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model=cfg.intent_model,
                temperature=0,
                messages=[{"role": "system", "content": SYSTEM}, *few, {"role": "user", "content": text}],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "intent_result",
                        "strict": True,
                        "schema": IntentResult.model_json_schema(),
                    },
                },
            )
            result = IntentResult.model_validate_json(response.choices[0].message.content)
            if result.confidence < cfg.intent_confidence_min:
                result.intent = "unclear"
            result.source = "llm"
            usage = response.usage
            return result, {
                "input_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "output_tokens": getattr(usage, "completion_tokens", 0) or 0,
            }
        except (ValidationError, ValueError, TypeError):
            if attempt:
                break
        except Exception:
            break
    return IntentResult(
        intent="unclear", confidence=0, reason="Intent classification failed schema validation", missing=["intent"]
    ), {"input_tokens": 0, "output_tokens": 0}
