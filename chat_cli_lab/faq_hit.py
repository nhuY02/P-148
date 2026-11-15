"""Fail-closed validation of a Jev-selected FAQ before reading its answer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import re
from typing import Callable

from data_source import fold
from offline_rules import classify_offline
from parse import has_private_data
from settings import number
from storage import FAQStore, cache_payload_hash, now_utc


@dataclass(frozen=True)
class HitCheck:
    valid: bool
    reason: str
    row: dict | None = None
    items: list[dict] | None = None


def validate_review_exact(row: dict, message: str) -> HitCheck:
    """Allow an exact draft FAQ answer only with an explicit unverified label."""
    from verified_cache import request_text

    if (row['status'] != 'review_only' or row['validation_version'] != 0
            or request_text(row['canonical_question']) != request_text(message)):
        return HitCheck(False, 'review_not_exact')
    try:
        items = json.loads(row['answer'])
    except (TypeError, ValueError):
        return HitCheck(False, 'review_invalid_json')
    if (not isinstance(items, list) or not items or any(
            not isinstance(item, dict) or not isinstance(item.get('text'), str)
            or not item['text'].strip() or has_private_data(item['text'])
            or not isinstance(item.get('sources'), list)
            for item in items)):
        return HitCheck(False, 'review_invalid_answer')
    for item in items:
        if any(not isinstance(source, dict) or
               not all(isinstance(source.get(k), str) and source[k]
                       for k in ('source_id', 'title', 'evidence_level')) or
               source.get('url') is not None and not isinstance(source['url'], str)
               for source in item['sources']):
            return HitCheck(False, 'review_invalid_source')
    return HitCheck(True, 'review_only_exact_unverified', row, items)


_NUMBER = re.compile(
    r"(?<![a-z0-9])(?P<value>\d+(?:[.,]\d+)*)\s*"
    r"(?P<unit>km/h|km/ngay|km|gio|trieu|tr\b|vnd|dong|pin|%)?"
)


def _operator(prefix: str) -> str:
    tail = prefix[-22:]
    for pattern, operator in (
        (r"(?:<=|khong\s+qua|toi\s+da)\s*$", "<="),
        (r"(?:<|duoi|nho\s+hon)\s*$", "<"),
        (r"(?:>=|it\s+nhat|toi\s+thieu)\s*$", ">="),
        (r"(?:>|tren|lon\s+hon)\s*$", ">"),
        (r"(?:=|bang|dung)\s*$", "="),
    ):
        if re.search(pattern, tail):
            return operator
    return "unspecified"


def conditions_for(intent: str, parsed: dict, message: str, data,
                   key_for: Callable[[str, dict, str], str]) -> tuple[dict | None, str]:
    """Record the exact answer-changing code key and explicit numeric clauses."""
    if (parsed.get("signed_amount_ambiguous") or
            re.search(r"(?<!\w)[-−–]\s*\d", message)):
        return None, "ambiguous_signed_number"
    if has_private_data(message) or any(parsed.get(name) for name in (
            "student", "university_student", "delivery_rider", "too_expensive")) or any(
            parsed.get(name) is not None for name in (
                "age_years", "budget_vnd", "monthly_income_vnd", "daily_km",
                "down_payment_vnd", "monthly_payment_limit_vnd", "term_months")):
        return None, "session_specific"
    if parsed.get("unresolved_vehicle") or parsed.get("ambiguous_vehicle"):
        return None, "ambiguous_vehicle"
    clean = fold(message)
    for vehicle_id in parsed.get("explicit_vehicles") or []:
        name = fold(data.by_id[vehicle_id]["name"])
        clean = re.sub(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", " ", clean)
    numeric = []
    for match in _NUMBER.finditer(clean):
        unit = match.group("unit")
        if not unit:
            return None, "unverified_numeric_unit"
        numeric.append({"value": match.group("value").replace(",", "."),
                        "operator": _operator(clean[:match.start()]), "unit": unit})
    return {"semantic_key": key_for(intent, parsed, message),
            "numeric": numeric}, "ok"


def validate_hit(decision: dict, candidates: list[dict], message: str, parsed: dict,
                 store: FAQStore, data, key_for: Callable[[str, dict, str], str],
                 at: datetime | None = None) -> HitCheck:
    selected = decision["selected_key"]
    if selected is None:
        return HitCheck(False, "no_selection")
    if selected not in {item["canonical_key"] for item in candidates}:
        return HitCheck(False, "key_not_shortlisted")
    if decision["relevance"] != "related":
        return HitCheck(False, "relevance_not_related")
    if decision["confidence"] < min(number("P148_JEV_FAQ_MIN_CONFIDENCE", 0.8, 0.0, 1.0),
                                    number("P148_JEV_VERIFIED_FAQ_MIN_CONFIDENCE", 0.7, 0.0, 1.0)):
        return HitCheck(False, "low_confidence")
    row = store.peek(selected)
    if row is None:
        return HitCheck(False, "missing_row")
    if row["data_fingerprint"] != data.fingerprint:
        return HitCheck(False, "fingerprint_changed")
    try:
        expiry = datetime.fromisoformat(row["expires_at"])
        if expiry.tzinfo is None or expiry <= (at or now_utc()):
            return HitCheck(False, "expired")
    except (TypeError, ValueError):
        return HitCheck(False, "invalid_expiry")
    if row["status"] != "grounded":
        return HitCheck(False, "not_grounded")
    if row["parameterized"] or row["intent"] == "recommendation":
        return HitCheck(False, "parameterized")
    if row["validation_version"] not in {2, 3}:
        return HitCheck(False, "legacy_unverified")
    if not row["canonical_question"].strip() or has_private_data(row["canonical_question"]):
        return HitCheck(False, "private_or_blank_question")
    if row['validation_version'] == 3:
        from verified_cache import check_answer, scope, public_request, alias_scope_matches
        try:
            metadata = json.loads(row['conditions_json'])
            if not isinstance(metadata, dict):
                raise ValueError('invalid cached source metadata')
            if (store.alias_matches(selected, message, scope(parsed)) and public_request(message, parsed)
                    and alias_scope_matches(metadata, parsed, data)):
                items = check_answer(row, metadata, metadata['original_question'], {**parsed, **metadata['scope']}, data)
                return HitCheck(True, 'validated_source_alias', row, items)
            items = check_answer(row, metadata, message, parsed, data)
            return HitCheck(True, 'validated_source_answer', row, items)
        except (ValueError, KeyError, TypeError) as exc:
            return HitCheck(False, 'source_answer_revalidation:' + str(exc))
    if classify_offline(parsed)["intents"] != [row["intent"]]:
        return HitCheck(False, "intent_or_multi_question")
    conditions, reason = conditions_for(row["intent"], parsed, message, data, key_for)
    if conditions is None:
        return HitCheck(False, reason)
    try:
        stored_conditions = json.loads(row["conditions_json"])
    except (TypeError, ValueError):
        return HitCheck(False, "invalid_conditions")
    if (not isinstance(stored_conditions, dict) or
            {key: stored_conditions.get(key) for key in conditions} != conditions or
            (row["validation_version"] == 1 and stored_conditions.get("semantic_key") != row["canonical_key"])):
        return HitCheck(False, "condition_mismatch")
    try:
        sources = json.loads(row["sources_json"])
        items = json.loads(row["answer"])
    except (TypeError, ValueError):
        return HitCheck(False, "invalid_cached_json")
    if (not isinstance(sources, list) or not sources or
            not isinstance(items, list) or not items):
        return HitCheck(False, "missing_sources_or_answer")
    source_ids = set()
    for source in sources:
        if (not isinstance(source, dict) or not isinstance(source.get("source_id"), str)
                or source["source_id"] not in data.sources):
            return HitCheck(False, "invalid_source_id")
        source_ids.add(source["source_id"])
    validated_items = []
    answer_source_ids = set()
    for item in items:
        if (not isinstance(item, dict) or not isinstance(item.get("text"), str)
                or not item["text"].strip() or has_private_data(item["text"])
                or not isinstance(item.get("sources"), list) or not item["sources"]):
            return HitCheck(False, "invalid_answer_part")
        ids = []
        for source in item["sources"]:
            if (not isinstance(source, dict) or
                    source.get("source_id") not in source_ids):
                return HitCheck(False, "answer_source_mismatch")
            ids.append(source["source_id"])
            answer_source_ids.add(source["source_id"])
        validated_items.append({"text": item["text"],
                                "sources": [data.cite(source_id) for source_id in ids]})
    if answer_source_ids != source_ids:
        return HitCheck(False, "answer_source_mismatch")
    if stored_conditions.get("payload_hash") != cache_payload_hash(
            row["canonical_key"], row["canonical_question"], row["intent"],
            row["answer"], row["sources_json"], row["data_fingerprint"]):
        return HitCheck(False, "cache_payload_changed")
    if row["validation_version"] == 2:
        from public_faq import check_public
        try:
            check_public(row, stored_conditions, items, parsed, message, data)
        except (ValueError, KeyError, TypeError) as exc:
            return HitCheck(False, "public_revalidation:" + type(exc).__name__)
    elif decision["confidence"] < number("P148_JEV_FAQ_MIN_CONFIDENCE", 0.8, 0.0, 1.0):
        return HitCheck(False, "low_confidence")
    return HitCheck(True, "validated", row, validated_items)
