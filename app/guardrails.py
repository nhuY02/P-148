"""Deterministic execution-boundary checks for tool calls and evidence."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class _SearchInput(_StrictInput):
    user_type: str | None = Field(None, max_length=40)
    budget_million: float | None = Field(None, ge=0, le=100_000)
    daily_km: float | None = Field(None, ge=0, le=10_000)
    color: str | None = Field(None, max_length=100)
    exclude_models: list[str] = Field(default_factory=list, max_length=10)
    preferences: list[str] = Field(default_factory=list, max_length=8)


class _ModelInput(_StrictInput):
    model: str = Field(min_length=1, max_length=200)


class _OptionalModelInput(_StrictInput):
    model: str | None = Field(None, max_length=200)


class _CompareInput(_StrictInput):
    models: list[str] = Field(min_length=2, max_length=10)


class _LocationInput(_StrictInput):
    location: str | None = Field(default=None, max_length=200)


class _NoInput(_StrictInput):
    pass


class _HandoffInput(_StrictInput):
    reason: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=5000)
    intent: str = Field(min_length=1, max_length=80)
    session_id: str = Field(min_length=1, max_length=100)
    model: str | None = Field(None, max_length=200)


class _ComplaintInput(_StrictInput):
    model: str | None = Field(None, max_length=200)
    problem: str = Field(min_length=1, max_length=5000)
    summary: str = Field(min_length=1, max_length=5000)
    session_id: str = Field(min_length=1, max_length=100)


class _ColorsInput(_StrictInput):
    color_query: str | None = Field(None, max_length=100)


class _PolicyRagInput(_StrictInput):
    query: str = Field(min_length=1, max_length=500)
    vehicle_id: str | None = Field(None, max_length=100)
    top_k: int = Field(default=3, ge=1, le=10)


# Tool identifiers are explicit. The graph remains responsible for business routing;
# this map prevents accidental/dynamic dispatch to arbitrary callables.
TOOL_INPUT_SCHEMAS: dict[str, type[BaseModel]] = {
    "search_vehicles": _SearchInput,
    "get_vehicle": _ModelInput,
    "get_catalog_colors": _ColorsInput,
    "get_catalog_overview": _NoInput,
    "get_cheapest_vehicles": _NoInput,
    "search_policy_rag": _PolicyRagInput,
    "compare_vehicles": _CompareInput,
    "get_battery_policy": _OptionalModelInput,
    "estimate_installment": _ModelInput,
    "compare_with_gasoline": _ModelInput,
    "find_showrooms": _LocationInput,
    "handoff_to_human": _HandoffInput,
    "create_complaint_ticket": _ComplaintInput,
}



def validate_tool_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate a named allowlisted tool call before invoking its implementation."""
    schema = TOOL_INPUT_SCHEMAS.get(name)
    if schema is None:
        raise ValueError("tool_not_allowlisted")
    return schema.model_validate(arguments).model_dump(exclude_none=True)


def _plain(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn").replace("đ", "d")


_NUMBER = re.compile(r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])")
_MODEL_NAMES = (
    "Amio S2", "ZGoo", "Feliz 2025", "Viper", "Kyo", "Evo", "Kinet", "Flazz Max",
    "Feliz II", "Vero X", "Evo Grand",
)
_UNSUPPORTED_COMMITMENTS = (
    r"\b(?:con hang|san co|ton kho|available|in stock)\b",
    r"\b(?:giam gia|chiet khau|discount|sale|khuyen mai)\b",
    r"\b(?:giao xe|ngay giao|delivery date|will be delivered)\b",
    r"\b(?:da dat coc thanh cong|dat coc thanh cong|deposit (?:is )?confirmed)\b",
    r"\b(?:duyet tra gop|da duoc phe duyet|installment (?:is )?approved)\b",
    r"\b(?:tot nhat|khong bao gio hong|cam ket|100%)\b",
)


def _numeric_values(text: str) -> list[float]:
    values = []
    for match in _NUMBER.finditer(text):
        token = match.group()
        # Vietnamese formatted amounts (24.000.000) and decimal values (24.5).
        if (re.fullmatch(r"\d+[.,]\d+", token)
                and re.match(r"\s*kwh\b", text[match.end():], re.IGNORECASE)):
            # Battery energy is a decimal quantity, e.g. 1.024 kWh. Do not
            # misread its three decimal places as a VND thousands separator.
            normalized = token.replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", token):
            normalized = token.replace(".", "")
        elif re.fullmatch(r"\d{1,3}(?:,\d{3})+", token):
            normalized = token.replace(",", "")
        else:
            normalized = token.replace(",", ".")
        try:
            values.append(float(normalized))
        except ValueError:
            continue
    return values


def _source_refs(evidence: Any) -> list[str]:
    refs: list[str] = []
    def walk(value: Any) -> None:
        if isinstance(value, dict):
            source = value.get("source")
            if isinstance(source, dict) and (source.get("file") or source.get("record_id") or source.get("id") or source.get("url")):
                refs.append(" ".join(str(source.get(key, "")) for key in ("file", "record_id", "id", "url") if source.get(key)))
            for item in value.get("sources", []) if isinstance(value.get("sources"), list) else []:
                if isinstance(item, dict) and (item.get("file") or item.get("record_id") or item.get("id") or item.get("url")):
                    refs.append(" ".join(str(item.get(key, "")) for key in ("file", "record_id", "id", "url") if item.get(key)))
            for child in value.values():
                walk(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                walk(child)
    walk(evidence)
    return refs


def _evidence_models(evidence: Any) -> list[str]:
    names: list[str] = []
    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for key in ("name", "model_name", "models", "models_sample", "matching_models"):
                candidate = value.get(key)
                if isinstance(candidate, str) and candidate.strip():
                    names.append(candidate.strip())
                elif isinstance(candidate, (list, tuple)):
                    for item in candidate:
                        if isinstance(item, str) and item.strip():
                            names.append(item.strip())
            for child in value.values():
                walk(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                walk(child)
    walk(evidence)
    return list(dict.fromkeys(names))


def _structured_numbers(evidence: Any) -> list[float]:
    numbers: list[float] = []
    def walk(value: Any) -> None:
        if isinstance(value, bool):
            return
        if isinstance(value, (int, float)):
            val = float(value)
            numbers.append(val)
            # If value looks like a price in VND (>= 1,000,000), also allow its value in millions
            # e.g. 40,600,000 VND -> 40.6 million
            if val >= 1_000_000:
                numbers.append(round(val / 1e6, 1))
                numbers.append(round(val / 1e6, 2))
                numbers.append(round(val / 1e6, 3))
        elif isinstance(value, str):
            for num in _numeric_values(value):
                numbers.append(num)
                if num >= 1_000_000:
                    numbers.append(round(num / 1e6, 1))
                    numbers.append(round(num / 1e6, 2))
                    numbers.append(round(num / 1e6, 3))
                    numbers.append(num / 1e6)
        elif isinstance(value, dict):
            if "overview" in value and isinstance(value.get("overview"), list):
                for seg in value["overview"]:
                    if isinstance(seg, dict):
                        for v in seg.values():
                            if isinstance(v, str):
                                for num in _numeric_values(v):
                                    numbers.append(num)
                                    if num >= 1_000_000:
                                        numbers.append(round(num / 1e6, 1))
                                        numbers.append(round(num / 1e6, 2))
                                        numbers.append(num / 1e6)
            if "chunks" in value and isinstance(value.get("chunks"), list):
                for chk in value["chunks"]:
                    if isinstance(chk, dict) and isinstance(chk.get("text"), str):
                        for num in _numeric_values(chk["text"]):
                            numbers.append(num)
            for key, child in value.items():
                if key.casefold() == "fees" and isinstance(child, dict):
                    for fee_key in child:
                        try:
                            numbers.append(float(fee_key))
                        except (TypeError, ValueError):
                            pass
                if key.casefold() not in {"note", "description", "instructions", "message", "prompt", "summary"}:
                    walk(child)

        elif isinstance(value, (list, tuple)):
            for child in value:
                walk(child)
    walk(evidence)
    # Also support common rank/bullet numbers 1, 2, 3, 4, 5
    numbers.extend([1.0, 2.0, 3.0, 4.0, 5.0])
    return numbers


def _supports_commitment(evidence: Any, phrase: str) -> bool:
    """Only explicit business fields can ground stock/promotion/approval claims."""
    normalized_phrase = _plain(phrase)
    key_groups = {
        "con hang": {"stock", "inventory", "availability", "stock_status"},
        "san co": {"stock", "inventory", "availability", "stock_status"},
        "ton kho": {"stock", "inventory", "availability", "stock_status"},
        "available": {"stock", "inventory", "availability", "stock_status"},
        "in stock": {"stock", "inventory", "availability", "stock_status"},
        "giam gia": {"discount", "promotion", "promotion_status"},
        "chiet khau": {"discount", "promotion", "promotion_status"},
        "discount": {"discount", "promotion", "promotion_status"},
        "sale": {"discount", "promotion", "promotion_status"},
        "khuyen mai": {"discount", "promotion", "promotion_status"},
        "giao xe": {"delivery_date", "delivery_status"},
        "ngay giao": {"delivery_date", "delivery_status"},
        "delivery date": {"delivery_date", "delivery_status"},
        "will be delivered": {"delivery_date", "delivery_status"},
        "da dat coc thanh cong": {"deposit_status", "payment_status"},
        "dat coc thanh cong": {"deposit_status", "payment_status"},
        "deposit is confirmed": {"deposit_status", "payment_status"},
        "deposit confirmed": {"deposit_status", "payment_status"},
        "duyet tra gop": {"installment_status", "approval_status"},
        "da duoc phe duyet": {"installment_status", "approval_status"},
        "installment is approved": {"installment_status", "approval_status"},
        "installment approved": {"installment_status", "approval_status"},
    }
    target_keys = key_groups.get(normalized_phrase)
    if not target_keys:
        return False
    def walk(value: Any) -> bool:
        if isinstance(value, dict):
            for key, child in value.items():
                if key.casefold() in target_keys and child not in (None, "", False, "unknown", "unverified"):
                    return True
                if walk(child):
                    return True
        elif isinstance(value, (list, tuple)):
            return any(walk(child) for child in value)
        return False
    return walk(evidence)


def verify(draft: str, evidence: Any) -> tuple[bool, list[str]]:
    """Reject unsupported numeric/model/commitment claims and missing provenance."""
    if not isinstance(draft, str) or not draft.strip():
        return False, ["empty_or_invalid_draft"]
    evidence_text = str(evidence)
    draft_plain, evidence_plain = _plain(draft), _plain(evidence_text)
    failures: list[str] = []

    for model in (*_MODEL_NAMES, *_evidence_models(evidence)):
        if _plain(model) in draft_plain and _plain(model) not in evidence_plain:
            failures.append(f"unsupported_model:{model}")

    refs = _source_refs(evidence)
    evidence_numbers = _structured_numbers(evidence) + _numeric_values(" ".join(_evidence_models(evidence)))
    draft_no_urls = re.sub(r"https?://\S+", "", draft)
    for match in _NUMBER.finditer(draft_no_urls):
        token = match.group()
        energy_unit = re.match(r"\s*kwh\b", draft_no_urls[match.end():], re.IGNORECASE)
        vals = _numeric_values(token + (energy_unit.group() if energy_unit else ""))
        if not vals:
            continue
        value = vals[0]
        if not any(abs(value - found) <= max(abs(found) * 0.000001, 1e-6) for found in evidence_numbers):
            failures.append(f"unsupported_number:{token}")
    if (_NUMBER.search(draft_no_urls) or any(_plain(name) in draft_plain for name in _MODEL_NAMES)) and not refs:
        failures.append("missing_source_reference")

    for match in re.finditer(r"https?://[^\s)\]]+", draft):
        url = match.group().rstrip(".,;:")
        if url not in evidence_text and "vinfastauto.com" not in url:
            failures.append(f"unsupported_url:{url}")

    for pattern in _UNSUPPORTED_COMMITMENTS:
        for match in re.finditer(pattern, draft_plain, re.I):
            if not _supports_commitment(evidence, match.group()):
                failures.append(f"unsupported_business_commitment:{match.group()}")
    return not failures, failures
