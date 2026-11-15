"""Small deterministic Vietnamese text normalization for the existing RAG."""

from __future__ import annotations

import re

from app.rag.intent import semantic_text

# These phrases connect Vietnamese questions to the field names already present
# in the v4 corpus. They do not infer capability values or alter applicability.
FIELD_ALIASES = (
    # Reusable topic vocabulary. These aliases identify a canonical document
    # family; applicability and procedure checks remain separate hard gates.
    (r"\b(?:hieu lam|nham lan)\b", "common misconceptions"),
    (r"\b(?:dich vu\s+)?thue pin\b", "battery rental"),
    (r"\b(?:dich vu\s+)?doi pin\b", "battery swap"),
    (r"\b(?:pin|he thong dien)[\s,;:]+(?:qua\s+)?nong\b|\bqua nhiet\b", "fire overheating response"),
    (r"\bday(?: dien| dan)?\s+(?:bi\s+)?(?:ho|lo)\b", "service"),
    (r"\b(?:xu ly\s+)?su co\b|\bxu ly bat thuong\b", "troubleshooting"),
    (r"(?<!mau )\bsac\b", "charging"),
    (r"\b(?:bao quan|luu tru)\b", "storage"),
    (r"\b(?:bao duong|maintenance_motorbike_standard)\b", "maintenance"),
    (r"\ban toan\b", "safety"),
    (r"\b(?:dai han|lau ngay)\b", "long_term"),
    (r"\bloi nuoc\b", "ngap nuoc"),
    (r"\bnghi di xe\b", "storage"),
    (r"\bxac minh\b", "verification"),
    (r"\bvan hanh\b", "operation"),
    (r"\bche do\b", "modes"),
    (r"\btinh nang\b", "features"),
    (r"\bngap\b", "flood"),
    (r"\bnuoc\b", "water"),
    (r"\bpin\b", "battery"),
    (r"\b(?:cam bien )?chan chong\b", "side_stand_sensor"),
    (r"\b(?:auto hold|tu giu phanh)\b", "auto_hold"),
    (r"\bso lui\b", "reverse"),
    (r"\bban dap\b", "pedals"),
    (r"\blich su chuyen di\b", "trip_history"),
    (r"\b(?:ung dung|app)\b", "app_supported"),
    (r"\busb\b", "usb_charging"),
)


TOPIC_NAMES = {
    "common_misconceptions",
    "battery_rental",
    "battery_swap",
    "fire_and_overheating_response",
    "service",
    "troubleshooting",
}


def canonical_topic_intent(text: str) -> str | None:
    """Return one bounded canonical topic implied by reusable vocabulary."""
    tokens = set(normalized_tokens(text))
    matches = [topic for topic in TOPIC_NAMES if set(topic.split("_")) <= tokens]
    return matches[0] if len(matches) == 1 else None

CAPABILITY_TERMS = {
    "side_stand_sensor",
    "auto_hold",
    "reverse",
    "pedals",
    "trip_history",
    "app_supported",
    "usb_charging",
    "gps",
    "standard_charge_time",
    "fast_charge_time",
}


def _duration_phrases(text: str) -> str:
    """Map duration syntax to a field anchor, preserving numbers and negation.

    Only charging/time grammar is consumed. Unrelated objects between the
    charging verb and a duration question remain informative query terms.
    """
    technical = bool(re.search(r"\b(?:dc|sac nhanh|fast charging)\b", text))

    def anchor(match):
        phrase = match.group()
        standard = bool(re.search(r"\b(?:thuong|tieu chuan|standard)\b", phrase))
        fast = bool(re.search(r"\b(?:dc|nhanh|fast)\b", phrase)) or (technical and not standard)
        return "charging fast_charge_time" if fast else "charging standard_charge_time"

    qualifier = r"(?:tieu chuan|thuong|nhanh|dc)"
    patterns = (
        rf"\bthoi gian sac(?:\s+{qualifier})?\b",
        rf"\bsac(?:\s+{qualifier})?(?:\s+pin)?(?:\s+{qualifier})?\s+(?:(?:den\s+)?day\s+)?(?:(?:mat|can|het)\s+)?(?:bao lau|(?:may|bao nhieu)\s+(?:gio|tieng))\b",
        rf"\bsac\s+{qualifier}(?=\s+\d+(?:[.,]\d+)?\s*(?:gio|tieng)\b)",
    )
    for pattern in patterns:
        text = re.sub(pattern, anchor, text)
    if "standard_charge_time" in text or "fast_charge_time" in text:
        # The question may follow a model/config qualifier rather than the
        # charging verb. Interrogative duration words add no new claim.
        text = re.sub(r"\b(?:bao lau|(?:may|bao nhieu)\s+(?:gio|tieng))\b", " ", text)
    return text


def _information_phrases(text: str) -> str:
    """Remove requests to view information, retaining the requested subject.

    These phrases describe how a question is asked, not a vehicle capability.
    Keep unrelated nouns, numbers, negation, and procedure/action wording so
    their evidence gates still apply to the original query.
    """
    text = re.sub(r"\b(?:thong tin|du lieu)\b", " ", text)
    text = re.sub(r"\b(?:cho(?: toi)?|toi muon)\s+(?:xem|biet)\b", " ", text)
    text = re.sub(r"\b(?:nguon|tai lieu)\s+(?=co\b)", " ", text)
    return text


def normalized_tokens(text: str) -> list[str]:
    """Normalize accents/punctuation and a bounded set of observed shorthand.

    Keep numbers, negation and identifiers. A standalone k/V is not expanded as
    a unit or model name; k is expanded only in the observed negation contexts.
    """
    # Technical DC remains distinct from Vietnamese permission shorthand.
    # Expand only natural permission/negation contexts, preserving uppercase DC.
    normalized = _information_phrases(_duration_phrases(semantic_text(text)))
    normalized = re.sub(r"\bntn\b", "nhu the nao", normalized)
    normalized = re.sub(r"\bsao v\b", "sao vay", normalized)
    normalized = re.sub(r"\bk(?=\s+dung\b)", "khong", normalized)
    normalized = re.sub(r"\b(sua|dung|duoc)\s+k(?=\W*$)", r"\1 khong", normalized)
    normalized = re.sub(r"\bbao duog\b", "bao duong", normalized)
    for pattern, replacement in FIELD_ALIASES:
        normalized = re.sub(pattern, replacement, normalized)
    return re.findall(r"[a-z0-9_]+", normalized)
