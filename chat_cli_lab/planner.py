"""Verify model-authored QueryFrames before any catalog lookup or legacy bridge."""
from __future__ import annotations

import re

from contract import ContractError, MONEY_UNITS, validate_query_frame
from data_source import fold
from parse import ATTRIBUTE_PATTERNS, budget_vnd, has_private_data


FIELD_UNITS = {
    **MONEY_UNITS,
    "price_vnd": "vnd", "range_km": "km", "charging_hours": "hour",
    "daily_distance_km": "km/day", "battery_count": "count",
    "feature": "boolean", "policy": "text", "safety": "text",
    "max_speed_kmh": "km/h", "max_motor_power_w": "W",
    "seat_height_mm": "mm", "storage_liters": "L", "payload_kg": "kg",
    "vehicle_weight_kg": "kg", "chemistry": "text",
    "charge_type": None, "price_type": None,
}
MONEY_PATTERN = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:triệu|tr\b|vnd\b|đồng\b)(?:\s*/\s*tháng)?",
    re.IGNORECASE,
)
ROLE_PATTERN = re.compile(
    r"luong|thu nhap|ngan sach|han muc|tra truoc|gop toi da|"
    r"muc gop|tra moi thang|gop moi thang",
)


def verified_conditions(message: str, slots: dict) -> set[tuple]:
    """Build typed numeric signatures only from independently parsed text."""
    found: set[tuple] = set()
    for match in MONEY_PATTERN.finditer(message):
        span = match.group()
        amount = budget_vnd(span)
        if amount is None or amount <= 0:
            continue
        before = message[max(0, match.start() - 60):match.start()]
        separators = list(re.finditer(r"[,;.!?]|\b(?:và|nhưng)\b", before,
                                      re.IGNORECASE))
        local_start = separators[-1].end() if separators else 0
        local_before = before[local_start:]
        cues = list(ROLE_PATTERN.finditer(fold(local_before)))
        cue = cues[-1].group() if cues else None
        if cue in {"luong", "thu nhap"}:
            field, operator = "monthly_income", "="
        elif cue == "tra truoc":
            field, operator = "down_payment", "="
        elif cue in {"gop toi da", "muc gop", "tra moi thang", "gop moi thang"}:
            field, operator = "monthly_payment_limit", "<="
        elif cue in {"ngan sach", "han muc"}:
            field, operator = "purchase_budget", "<="
        elif (re.search(r"neu\s+len|tang\s+len", fold(local_before))
              and re.search(r"ngan sach|han muc", fold(message[:match.start()]))):
            field, operator = "purchase_budget", "<="
        elif slots.get("budget_vnd") == amount and not slots.get("monthly_income_vnd"):
            field, operator = "purchase_budget", "<="
        elif slots.get("quoted_amount_vnd") == amount:
            field, operator = "price_vnd", "="
        else:
            continue
        if field == "purchase_budget" and re.search(r"\bduoi\s*$", fold(before)):
            operator = "<"
        unit = FIELD_UNITS[field]
        spans = [span]
        if cues:
            # Preserve the model's possible full role phrase as a second exact
            # span; its start is based on the unmodified input substring.
            start = match.start() - len(before) + local_start + cues[-1].start()
            spans.append(message[start:match.end()])
        for raw_span in spans:
            found.add((field, operator, amount, unit, raw_span))

    daily = slots.get("daily_km")
    if daily is not None:
        for match in re.finditer(r"\d+(?:[.,]\d+)?\s*(?:km|cây)(?:\s*/\s*ngày)?",
                                 message, re.IGNORECASE):
            raw_span = match.group()
            value = float(re.match(r"\d+(?:[.,]\d+)?", raw_span).group().replace(",", "."))
            if value == daily:
                found.add(("daily_distance_km", "=", value, "km/day", raw_span))

    count = slots.get("battery_count")
    if count is not None:
        for match in re.finditer(r"\b\d+\s*(?:cục\s+)?pin\b", message, re.IGNORECASE):
            if int(re.match(r"\d+", match.group()).group()) == count:
                found.add(("battery_count", "=", count, "count", match.group()))

    if slots.get("attribute") == "max_speed_kmh":
        for match in re.finditer(r"\b\d+(?:[.,]\d+)?\s*km/h\b", message, re.IGNORECASE):
            before = fold(message[max(0, match.start() - 25):match.start()])
            operator = ("<" if re.search(r"duoi\s*$", before) else
                        "<=" if re.search(r"khong qua\s*$|toi da\s*$", before) else
                        "=" if re.search(r"bang\s*$", before) else None)
            if operator:
                value = float(re.match(r"\d+(?:[.,]\d+)?", match.group()).group()
                              .replace(",", "."))
                found.add(("max_speed_kmh", operator, value, "km/h", match.group()))
    charge_type = slots.get("charge_type")
    if charge_type in {"fast", "standard"}:
        pattern = (r"sạc\s+nhanh(?:\s+DC)?|fast\s*charging" if charge_type == "fast"
                   else r"sạc\s+(?:tiêu\s+chuẩn|thường|bình\s+thường)")
        for match in re.finditer(pattern, message, re.IGNORECASE):
            found.add(("charge_type", "=", charge_type, None, match.group()))
    price_type = slots.get("price_type")
    if price_type in {"vehicle_without_battery", "purchase_with_battery"}:
        pattern = (r"chưa\s+(?:gồm\s+)?pin|không\s+(?:kèm|gồm)\s+pin"
                   if price_type == "vehicle_without_battery" else
                   r"(?:có|kèm|gồm)\s+pin")
        for match in re.finditer(pattern, message, re.IGNORECASE):
            found.add(("price_type", "=", price_type, None, match.group()))
    return found


def requested_topics(slots):
    return set(slots.get('context_fields', [])) | {name for name, present in (
        ('safety', slots.get('safety_topic')), ('feature', slots.get('feature')),
        ('policy', slots.get('policy_topic')), (slots.get('attribute'), slots.get('attribute')))
        if present}


def _field_supported(field: str | None, slots: dict) -> bool:
    if field is None:
        return True
    if field in slots.get('context_fields', []):
        return True
    q = slots["normalized_message"]
    if field in MONEY_UNITS or field in {"daily_distance_km", "battery_count",
                                         "charge_type", "price_type"}:
        return False  # These describe user conditions, not catalog fields.
    if field == "price_vnd":
        return bool(slots.get("ask_battery_inclusion") or re.search(
            r"\bgia\b|bao nhieu tien|re hon|dat hon|re nhat|dat nhat", q))
    if field == "range_km":
        return bool(re.search(r"tam hoat dong|quang duong|bao xa|di duoc.*km", q))
    if field == "charging_hours":
        return bool(re.search(r"\bsac\b|nap dien", q))
    if field == "feature":
        return slots.get("feature") is not None
    if field == "policy":
        return slots.get("policy_topic") is not None
    if field == "safety":
        return bool(re.search(r"an toan|chong chay|chay no|qua nhiet", q))
    if field in ATTRIBUTE_PATTERNS:
        return slots.get("attribute") == field
    return False


def validate_planner_frame(frame: object, *, message: str, slots: dict,
                           catalog_ids: set[str]) -> dict:
    """Apply runtime bounds and text/slot checks around the part-01 contract."""
    if len(message) > 1000:
        raise ContractError("planner: message too long")
    verified = verified_conditions(message, slots)
    checked = validate_query_frame(
        frame, raw_message=message, catalog_ids=catalog_ids,
        field_units=FIELD_UNITS, verified_conditions=verified)
    units = checked["question_units"]
    if len(units) > 4 or any(len(unit["entity_ids"]) > 4 or
                             len(unit["conditions"]) > 6 or
                             (unit["canonical_question"] is not None and
                              len(unit["canonical_question"]) > 250)
                             for unit in units):
        raise ContractError("planner: too many or oversized units")
    operation = checked["operation"]
    if operation == "clarify":
        question = checked["clarification_question"]
        if len(question) > 200 or has_private_data(question):
            raise ContractError("planner: unsafe clarification")
        introduced = set(re.findall(r"\d+(?:[.,]\d+)?", question)) - set(
            re.findall(r"\d+(?:[.,]\d+)?", message))
        if introduced:
            raise ContractError("planner: clarification adds a number")
        return checked
    if operation == "out_of_scope":
        if (slots.get("explicit_vehicles") or slots.get("budget_vnd") is not None
                or slots.get('safety_topic') or slots.get('context_fields')
                or slots.get("monthly_income_vnd") is not None
                or re.search(r"\b(?:xe|pin|sac|mua|goi y|luong|thu nhap)\b",
                             slots["normalized_message"])):
            raise ContractError("planner: out_of_scope conflicts with domain signal")
        return checked

    # A sourced catalog name does not prove a requested capability. Fail before
    # executing an unfiltered list/recommend that drops a typed topic.
    topics = requested_topics(slots)
    q = slots['normalized_message']
    minimum_price = bool(re.search(r'\bre nhat\b|\bgia\b.*\bthap nhat\b', q))
    maximum_price = bool(re.search(r'\bdat nhat\b|\bgia\b.*\bcao nhat\b', q))
    if minimum_price and maximum_price and operation != 'multi':
        raise ContractError('planner: multiple price extrema require separate units')
    if minimum_price and not any(u['operation'] == 'minimum' and u['field'] == 'price_vnd' for u in units):
        raise ContractError('planner: minimum price request omitted')
    if maximum_price and not any(u['operation'] == 'maximum' and u['field'] == 'price_vnd' for u in units):
        raise ContractError('planner: maximum price request omitted')
    for unit in units:
        if unit['operation'] in {'list', 'recommend'}:
            retained = {c['field'] for c in unit['conditions']}
            if topics - retained:
                raise ContractError('planner: requested_topic_omitted')

    available = set(slots.get("vehicles") or [])
    present = {(condition["field"], condition["value"])
               for unit in units for condition in unit["conditions"]}
    required_money = {(field, value) for field, _, value, _, _ in verified
                      if field in MONEY_UNITS}
    if not required_money.issubset(present):
        raise ContractError("planner: verified money role omitted from frame")
    for field, slot in (("purchase_budget", "budget_vnd"),
                        ("monthly_income", "monthly_income_vnd"),
                        ("down_payment", "down_payment_vnd"),
                        ("monthly_payment_limit", "monthly_payment_limit_vnd")):
        amount = slots.get(slot)
        if amount is not None and (field, amount) not in present:
            raise ContractError("planner: parsed money role omitted from frame")
    if (any(unit["field"] == "charging_hours" for unit in units)
            and slots.get("charge_type") in {"fast", "standard"}
            and ("charge_type", slots["charge_type"]) not in present):
        raise ContractError("planner: charging condition omitted from frame")
    if (any(unit["field"] == "price_vnd" for unit in units)
            and slots.get("price_type") in {"vehicle_without_battery",
                                             "purchase_with_battery"}
            and ("price_type", slots["price_type"]) not in present):
        raise ContractError("planner: price condition omitted from frame")
    for unit in units:
        if unit['operation'] in {'minimum', 'maximum'}:
            if slots.get('unresolved_vehicle'):
                raise ContractError('planner: unknown vehicle scope for price extremum')
            named_scope = re.search(r'\bxe\s+(.{2,45}?)\s+nao\s+(?:re|dat)\s+nhat\b', q)
            if (named_scope and not slots.get('explicit_vehicles') and
                    named_scope.group(1) not in {'dien', 'may dien'}):
                raise ContractError('planner: unverified named scope for price extremum')
            if unit['field'] != 'price_vnd' or unit['negated']:
                raise ContractError('planner: price extrema require a positive price field')
            if not (minimum_price if unit['operation'] == 'minimum' else maximum_price):
                raise ContractError('planner: price extremum not requested')
            if not set(slots.get('explicit_vehicles', [])).issubset(unit['entity_ids']):
                raise ContractError('planner: extremum omitted named vehicles')
        if not set(unit["entity_ids"]).issubset(available) or (
                slots.get("unresolved_vehicle") and unit["entity_ids"]):
            raise ContractError("planner: entity not grounded in message/session")
        if unit["operation"] == "compare" and len(unit["entity_ids"]) != 2:
            raise ContractError("planner: comparison needs two verified entities")
        if unit["operation"] in {"list", "recommend"} and unit["field"] is not None:
            raise ContractError("planner: list/recommend cannot select a fact field")
        if unit["operation"] == "lookup" and unit["field"] is None and not re.search(
                r"thong tin|gioi thieu|tong quan", slots["normalized_message"]):
            raise ContractError("planner: lookup needs a requested field")
        if not _field_supported(unit["field"], slots):
            raise ContractError("planner: field not supported by question")
        if unit["negated"] and not (
                slots.get("negated_feature") or re.search(
                    r"\bkhong\s+(?:muon|goi y|chon|mua|co)\b",
                    slots["normalized_message"])):
            raise ContractError("planner: ungrounded negation")
        if unit["field"] == "feature" and bool(unit["negated"]) != bool(
                slots.get("negated_feature")):
            raise ContractError("planner: feature negation mismatch")
        if (unit["operation"] == "recommend" and re.search(
                r"\bkhong\s+goi\s+y\b", slots["normalized_message"])
                and not unit["negated"]):
            raise ContractError("planner: negated recommendation mismatch")
    return checked


def frame_labels(frame: dict, slots: dict) -> dict:
    """Trace labels and typed session-only classification; never choose facts or execute intents."""
    intents = []
    for unit in frame["question_units"]:
        operation, field = unit["operation"], unit["field"]
        if operation == "recommend" and unit["negated"]:
            continue
        if operation == "recommend":
            intent = "recommendation"
        elif operation == "compare":
            intent = ("price" if field == "price_vnd" else
                      "range" if field == "range_km" else
                      "charging" if field == "charging_hours" else "comparison")
        elif operation == "list":
            intent = "variants"
        elif field == "price_vnd":
            intent = "price"
        elif field == "range_km":
            intent = "range"
        elif field == "charging_hours":
            intent = "charging"
        elif field in ATTRIBUTE_PATTERNS:
            intent = "spec"
        elif field == "feature":
            intent = "feature"
        elif field == "policy":
            intent = "policy"
        elif field == "safety":
            intent = "safety"
        else:
            intent = "overview"
        if intent not in intents:
            intents.append(intent)
    condition_fields = {condition["field"] for unit in frame["question_units"]
                        for condition in unit["conditions"]}
    only_profile = bool(condition_fields & {"monthly_income", "down_payment",
                                            "monthly_payment_limit"}) and not (
        condition_fields & {"purchase_budget"} or slots.get("explicit_vehicles") or
        re.search(r"\b(?:goi y|nen mua|phu hop|chon xe|tra gop|tra thang)\b", slots["normalized_message"]))
    if only_profile:
        return {"message_type": "profile", "intents": [],
                "needs_clarification": False, "multi_intent": False}
    kind = ("purchase" if re.search(r"\bmuon\s+mua\b|\btra\s+(?:gop|thang)\b",
                                    slots["normalized_message"]) else "question")
    return {"message_type": kind, "intents": intents,
            "needs_clarification": False, "multi_intent": len(intents) > 1}
