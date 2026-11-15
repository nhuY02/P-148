"""Typed FAQ gate contracts; QueryFrame is wired to live CLI from part 07."""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Mapping


class ContractError(ValueError):
    """A proposed model/executor payload does not satisfy the data contract."""


OPERATIONS = frozenset({"lookup", "list", "compare", "recommend", "explain", "minimum", "maximum"})
MONEY_UNITS = {
    "purchase_budget": "vnd",
    "monthly_income": "vnd_per_month",
    "down_payment": "vnd",
    "monthly_payment_limit": "vnd_per_month",
}
_SIGNED_NUMBER = re.compile(r"(?<![\w])(?:[-−–]|âm\b)\s*\d+(?:[.,]\d+)?", re.IGNORECASE)


def _shape(value: object, required: set[str], path: str) -> dict:
    if not isinstance(value, dict) or set(value) != required:
        raise ContractError(f"{path}: required keys are {sorted(required)}")
    return value


def _text(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{path}: non-empty string required")
    return value


def _list(value: object, path: str) -> list:
    if not isinstance(value, list):
        raise ContractError(f"{path}: list required")
    return value


def _condition(value: object, raw_message: str, field_units: Mapping[str, str | None],
               verified_conditions: Collection[tuple]) -> dict:
    item = _shape(value, {"field", "operator", "value", "unit", "raw_span"}, "condition")
    field = _text(item["field"], "condition.field")
    if field not in field_units:
        raise ContractError("condition: field/unit mismatch or unknown field")
    expected_unit = field_units[field]
    if expected_unit is None:
        if item["unit"] is not None or not isinstance(item["value"], str) or not item["value"].strip():
            raise ContractError("condition: categorical value needs text and null unit")
        number = item["value"]
        unit = None
    else:
        unit = _text(item["unit"], "condition.unit")
        if unit != expected_unit:
            raise ContractError("condition: field/unit mismatch or unknown field")
        number = item["value"]
        if (isinstance(number, bool) or not isinstance(number, (int, float))
                or not math.isfinite(number) or number < 0
                or (field in MONEY_UNITS and number == 0)):
            raise ContractError("condition.value: finite non-negative number required")
        if field in MONEY_UNITS and not isinstance(number, int):
            raise ContractError("condition.value: VND amount must be an integer")
    if field in MONEY_UNITS and unit != MONEY_UNITS[field]:
        raise ContractError("condition: money role/unit mismatch")
    if item["operator"] not in {"=", "<", "<=", ">", ">="}:
        raise ContractError("condition.operator: invalid value")
    if expected_unit is None and item["operator"] != "=":
        raise ContractError("condition: categorical condition requires equality")
    raw_span = _text(item["raw_span"], "condition.raw_span")
    if raw_span not in raw_message or _SIGNED_NUMBER.search(raw_span):
        raise ContractError("condition.raw_span: missing or signed/ambiguous")
    signature = (field, item["operator"], number, unit, raw_span)
    if signature not in verified_conditions:
        raise ContractError("condition: not independently verified from user text")
    return item


def validate_query_frame(payload: object, *, raw_message: str,
                         catalog_ids: Collection[str], field_units: Mapping[str, str | None],
                         verified_conditions: Collection[tuple] = ()) -> dict:
    """Validate an AI proposal against catalog/field lists and code-verified slots."""
    item = _shape(payload, {"operation", "question_units", "clarification_question"}, "QueryFrame")
    operation = item["operation"]
    units = _list(item["question_units"], "QueryFrame.question_units")
    clarification = item["clarification_question"]
    if _SIGNED_NUMBER.search(raw_message) and operation != "clarify":
        raise ContractError("QueryFrame: signed number needs clarification")
    if operation in {"clarify", "out_of_scope"}:
        if units:
            raise ContractError("QueryFrame: clarify/out_of_scope cannot execute units")
        if operation == "clarify":
            _text(clarification, "QueryFrame.clarification_question")
        elif clarification is not None:
            raise ContractError("QueryFrame: out_of_scope cannot ask clarification")
        return item
    if operation not in OPERATIONS | {"multi"} or not units or clarification is not None:
        raise ContractError("QueryFrame: invalid operation/units/clarification")
    unit_ops = []
    for index, raw_unit in enumerate(units):
        path = f"QueryFrame.question_units[{index}]"
        unit = _shape(raw_unit, {"operation", "entity_ids", "field", "conditions",
                                 "negated", "canonical_question"}, path)
        unit_op = unit["operation"]
        if unit_op not in OPERATIONS:
            raise ContractError(f"{path}.operation: invalid value")
        unit_ops.append(unit_op)
        entity_ids = _list(unit["entity_ids"], f"{path}.entity_ids")
        if any(not isinstance(entity_id, str) or entity_id not in catalog_ids
               for entity_id in entity_ids) or len(entity_ids) != len(set(entity_ids)):
            raise ContractError(f"{path}.entity_ids: unknown or repeated catalog ID")
        field = unit["field"]
        if field is not None and (not isinstance(field, str) or field not in field_units):
            raise ContractError(f"{path}.field: unknown field")
        if type(unit["negated"]) is not bool:
            raise ContractError(f"{path}.negated: boolean required")
        if unit["canonical_question"] is not None:
            _text(unit["canonical_question"], f"{path}.canonical_question")
        for condition in _list(unit["conditions"], f"{path}.conditions"):
            _condition(condition, raw_message, field_units, verified_conditions)
    if (operation == "multi" and len(units) < 2) or (
            operation != "multi" and any(unit_op != operation for unit_op in unit_ops)):
        raise ContractError("QueryFrame: envelope operation does not match units")
    return item


def validate_evidence_bundle(payload: object, *, trusted_facts: Mapping[str, dict]) -> dict:
    """Accept only executor-owned fact payloads, with no model-authored source/fact."""
    item = _shape(payload, {"status", "facts", "missing"}, "EvidenceBundle")
    status = item["status"]
    facts = _list(item["facts"], "EvidenceBundle.facts")
    missing = _list(item["missing"], "EvidenceBundle.missing")
    if status not in {"grounded", "partial", "no_evidence", "needs_info"}:
        raise ContractError("EvidenceBundle.status: invalid value")
    if any(not isinstance(reason, str) or not reason.strip() for reason in missing):
        raise ContractError("EvidenceBundle.missing: non-empty strings required")
    if ((status == "grounded" and (not facts or missing))
            or (status == "partial" and (not facts or not missing))
            or (status in {"no_evidence", "needs_info"} and (facts or not missing))):
        raise ContractError("EvidenceBundle: status/facts/missing mismatch")
    seen = set()
    for fact in facts:
        if not isinstance(fact, dict) or set(fact) != {
                "fact_id", "text", "source_id", "entity_id", "conditions"}:
            raise ContractError("EvidenceBundle.fact: invalid shape")
        fact_id = fact["fact_id"]
        _text(fact_id, "EvidenceBundle.fact.fact_id")
        _text(fact["text"], "EvidenceBundle.fact.text")
        _text(fact["source_id"], "EvidenceBundle.fact.source_id")
        if fact["entity_id"] is not None:
            _text(fact["entity_id"], "EvidenceBundle.fact.entity_id")
        conditions = _list(fact["conditions"], "EvidenceBundle.fact.conditions")
        for condition in conditions:
            detail = _shape(condition, {"field", "operator", "value", "unit"},
                            "EvidenceBundle.fact.conditions[]")
            _text(detail["field"], "EvidenceBundle.fact.conditions[].field")
            if detail["operator"] not in {"=", "<", "<=", ">", ">="}:
                raise ContractError("EvidenceBundle.fact.conditions[].operator: invalid value")
            value = detail["value"]
            if (not isinstance(value, (str, int, float, bool)) or value == ""
                    or (isinstance(value, float) and not math.isfinite(value))):
                raise ContractError("EvidenceBundle.fact.conditions[].value: invalid value")
            if detail["unit"] is not None:
                _text(detail["unit"], "EvidenceBundle.fact.conditions[].unit")
        if (not isinstance(fact_id, str) or fact_id in seen
                or fact_id not in trusted_facts or fact != trusted_facts[fact_id]):
            raise ContractError("EvidenceBundle.fact: not an exact executor-owned fact")
        seen.add(fact_id)
    return item
