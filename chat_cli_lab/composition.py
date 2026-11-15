"""Validate model wording against the answer parts selected from Data v4."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
import re

from data_source import fold, tokens
from grounded_writer import parse_proposal
from parse import has_private_data


# These words change the meaning of a product fact or a computed comparison.
CONDITION_WORDS = {"co", "khong", "chua", "vuot", "trong", "duoi", "tren",
                   "nhanh", "tieu", "chuan", "gom", "pin", "thue",
                   "lan", "banh", "hon", "re", "dat"}
STYLE_WORDS = {"theo", "du", "lieu", "hien", "tai", "thong", "tin",
               "nguon", "xac", "minh"}


def _numbers(value: str) -> Counter:
    values = []
    for token in re.findall(r"\d+(?:[.,]\d+)*", value):
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token):
            values.append(str(int(re.sub(r"[.,]", "", token))))
        elif re.fullmatch(r"\d+[.,]\d+", token):
            values.append(str(Decimal(token.replace(",", ".")).normalize()))
        else:
            values.append(str(int(token)))
    return Counter(values)


def validate_parts(proposed: list[dict], evidence: list[dict], data) -> dict[str, str]:
    """Fail closed when the writer changes a vehicle, number or condition.

    Citations are never accepted from the writer. They remain attached to the
    original code-selected items by the caller.
    """
    if not isinstance(proposed, list) or len(proposed) != len(evidence):
        raise ValueError("writer changed the number of evidence parts")
    result = {}
    for given, part in zip(evidence, proposed):
        if not isinstance(part, dict) or set(part) != {"id", "text"}:
            raise ValueError("writer returned an invalid part")
        if part["id"] != given["id"] or not isinstance(part["text"], str):
            raise ValueError("writer changed an evidence id")
        original, rewritten = given["text"], part["text"].strip()
        if not rewritten or len(rewritten) > 500 or "\n" in rewritten:
            raise ValueError("writer returned invalid wording")
        expected_vehicles = set(data.vehicles_in(original))
        actual_vehicles = set(data.vehicles_in(rewritten))
        if len(expected_vehicles) == 1 and not actual_vehicles:
            vehicle_id = next(iter(expected_vehicles))
            rewritten = f"{data.by_id[vehicle_id]['name']}: {rewritten}"
        if _numbers(rewritten) != _numbers(original):
            raise ValueError("writer changed a verified number")
        if set(data.vehicles_in(rewritten)) != expected_vehicles:
            raise ValueError("writer changed a vehicle")
        before, after = tokens(original), tokens(rewritten)
        before_words = set(re.findall(r"[a-z0-9]+", fold(original)))
        after_words = set(re.findall(r"[a-z0-9]+", fold(rewritten)))
        if (before_words & CONDITION_WORDS) != (after_words & CONDITION_WORDS):
            raise ValueError("writer changed an answer condition")
        if before - after:
            raise ValueError("writer omitted content from the evidence")
        if after - before - STYLE_WORDS:
            raise ValueError("writer added content absent from the evidence")
        if not _safe_wording(rewritten, original):
            raise ValueError("writer changed evidence order or relation")
        result[given["id"]] = rewritten
    return result


def _literal(text):
    """Preserve word order, signs, numbers, units and punctuation relations."""
    return re.sub(r"\s+", " ", text.strip()).casefold()


def _safe_wording(text, original):
    expected = _literal(original)
    prefixes = ("Theo dữ liệu: ", "Theo dữ liệu đã xác minh: ")
    return _literal(text) == expected or any(
        text.casefold().startswith(p.casefold()) and _literal(text[len(p):]) == expected
        for p in prefixes)


def canonical_reference(frame, bundles, data, raw_message):
    """Small auditable public-question whitelist; unsupported cases use null."""
    if (has_private_data(raw_message) or len(frame["question_units"]) != 1 or
            len(bundles) != 1 or bundles[0]["status"] != "grounded"):
        return None
    u = frame["question_units"][0]
    if u["operation"] != "lookup" or u["negated"] or len(u["entity_ids"]) != 1:
        return None
    if u["conditions"]:
        return None  # Regional/numeric/personal conditions need a later explicit template.
    name = data.by_id[u["entity_ids"][0]]["name"]
    if u["field"] == "price_vnd":
        conditions = [c for f in bundles[0]["facts"] for c in f["conditions"]]
        if any(c["field"] == "location" and c["value"] != "national" for c in conditions):
            return None
        if any(c["field"] == "price_type" and c["value"] == "purchase_with_battery" for c in conditions):
            return f"Giá mua gồm pin của {name} là bao nhiêu?"
    if u["field"] == "max_speed_kmh":
        return f"Tốc độ tối đa của {name} là bao nhiêu?"
    if u["field"] == "feature" and any(c["field"] == "feature" and c["value"] == "usb_charging"
                                        for f in bundles[0]["facts"] for c in f["conditions"]):
        return f"{name} có cổng USB không?"
    return None


def validate_grounded(proposal, frame, bundles, items, data, raw_message):
    """Accept literal evidence wording plus approved lead-ins; no bag-of-words."""
    proposal = parse_proposal(proposal)
    canonical = proposal["canonical_question"]
    reference = canonical_reference(frame, bundles, data, raw_message)
    if canonical is not None and (has_private_data(canonical) or reference is None or
                                  _literal(canonical) != _literal(reference)):
        raise ValueError("canonical_not_verified_public_question")
    trusted = {(f["text"], (f["source_id"],)) for b in bundles for f in b["facts"]}
    for item in items:
        ids = tuple(s["source_id"] for s in item["sources"])
        if ids and ((item["text"], ids) not in trusted or any(s not in data.sources for s in ids)):
            raise ValueError("citation_not_executor_owned")
        if any(s != data.cite(s["source_id"]) for s in item["sources"]):
            raise ValueError("citation_metadata_changed")
    parts = proposal["answer_parts"]
    if len(parts) != len(items):
        raise ValueError("answer_part_count_changed")
    rewrites = []
    for index, (part, original) in enumerate(zip(parts, items)):
        if part["id"] != f"item-{index}":
            raise ValueError("answer_part_id_or_order_changed")
        text = part["text"].strip()
        if not _safe_wording(text, original["text"]):
            raise ValueError("answer_content_or_condition_changed")
        rewrites.append({"text": text, "sources": original["sources"]})
    return rewrites, reference if canonical is not None else None
