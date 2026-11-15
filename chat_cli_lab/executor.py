"""Execute validated units against read-only DataSource; own all evidence IDs."""
from __future__ import annotations

import hashlib
import json
import operator
import re
import math
from data_source import value
from contract import validate_evidence_bundle
from planner import validate_planner_frame
from budget import purchase_ceiling
from installment import advise as installment_advice

OPS = {"=": operator.eq, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge}
ATTRIBUTES = {"max_speed_kmh": "performance", "max_motor_power_w": "performance",
              "seat_height_mm": "utility", "storage_liters": "utility",
              "payload_kg": "utility", "vehicle_weight_kg": "utility",
              "chemistry": "battery_system"}


def detail(field, val, unit=None):
    return {"field": field, "operator": "=", "value": val, "unit": unit}


class EvidenceExecutor:
    def __init__(self, data):
        self.data = data

    def _lookup(self, vehicle, field, conditions, slots):
        selected = {c["field"]: c["value"] for c in conditions}
        actual, number = [], None
        if field == "price_vnd":
            kind = selected.get("price_type", slots.get("price_type")) or "purchase_with_battery"
            if kind == "unspecified":
                kind = "purchase_with_battery"
            fact = self.data.price(vehicle, kind, slots.get("location"),
                                   slots.get("price_context") or "catalog_purchase")
            if fact:
                offer = next(o for o in vehicle["pricing"]["offers"] if o["offer_id"] == fact["offer_id"])
                actual = [detail("price_type", kind), detail("location", offer.get("location") or
                          offer.get("region") or "national"), detail("price_context",
                          offer.get("price_context", "catalog_purchase"))]
                count = value(offer.get("included_battery_count"))
                if count is not None:
                    actual.append(detail("battery_count", count, "count"))
                number = fact["number"]
        elif field == "range_km":
            count = selected.get("battery_count", slots.get("battery_count"))
            fact = self.data.range(vehicle, count)
            if fact:
                row = next(r for r in vehicle["ranges"] if r["config_id"] == fact["config_id"])
                actual = [detail("battery_count", value(row["battery_count"]), "count")]
                for key in ("test_conditions", "measurement_standard"):
                    if row.get(key):
                        actual.append(detail(key, str(row[key])))
                for key, unit in (("test_type", None), ("road_condition", None),
                                  ("test_speed_kmh", "km/h"), ("rider_weight_kg", "kg")):
                    observed = value(row.get(key)) if isinstance(row.get(key), dict) else row.get(key)
                    if observed is not None:
                        actual.append(detail(key, observed, unit))
                number = fact["number"]
        elif field == "charging_hours":
            kind = selected.get("charge_type", slots.get("charge_type")) or "standard"
            if kind == "unspecified":
                kind = "standard"
            method = slots.get("charge_method")
            # Standard duration alone does not verify AC or DC methodology.
            if kind == "standard" and method is not None:
                return None
            fact = self.data.charging(vehicle, kind, method=method)
            if fact:
                key = "fast_dc_charge_hours" if kind == "fast" else "standard_charge_hours"
                number = value(vehicle["charging"].get(key))
                actual = [detail("charge_type", kind), detail("charge_method",
                          "DC" if kind == "fast" else "unspecified")]
        elif field in ATTRIBUTES:
            fact = self.data.attribute_fact(vehicle, field)
            number = value(vehicle.get(ATTRIBUTES[field], {}).get(field))
        elif field == "feature":
            fact = self.data.feature_fact(vehicle, slots.get("feature"))
            actual = [detail("feature", slots["feature"])] if fact else []
        elif field == "policy":
            fact = self.data.policy_fact(slots.get("policy_topic"), vehicle,
                                         selected.get("battery_count", slots.get("battery_count")))
            actual = [detail("policy_topic", slots["policy_topic"])] if fact else []
            if fact:
                policy = next((p for p in self.data.policies if fact["id"].endswith(
                    ":" + p["policy_id"])), None)
                if policy:
                    for key, observed in sorted((policy.get("applicability") or {}).items()):
                        if isinstance(observed, (str, int, float, bool)):
                            actual.append(detail(key, observed))
                    if slots.get("policy_topic") == "rental" and selected.get("battery_count"):
                        actual.append(detail("battery_count", selected["battery_count"], "count"))
        else:
            return None
        if not fact:
            return None
        duration = slots.get("duration_limit_hours") if field == "charging_hours" else None
        if duration is not None:
            op = "<" if re.search(r"\bduoi\s+\d", slots["normalized_message"]) else "<="
            if not isinstance(number, (int, float)) or not OPS[op](number, duration):
                return None
            actual.append({"field": field, "operator": op, "value": duration, "unit": "hour"})
        for c in conditions:
            if c["field"] == field:
                if number is None or not isinstance(number, (int, float)) or not OPS[c["operator"]](number, c["value"]):
                    return None
                actual.append({key: c[key] for key in ("field", "operator", "value", "unit")})
            elif c["field"] not in {"price_type", "charge_type", "battery_count"}:
                return None  # Never discard an unimplemented filter.
            elif not any(a["field"] == c["field"] and a["value"] == c["value"] for a in actual):
                return None
        return fact, actual

    def _facts(self, row, field):
        fact, conditions = row
        result = []
        for source in fact["sources"]:
            if source["source_id"] not in self.data.sources:
                continue
            identity = json.dumps([self.data.fingerprint, fact["id"], fact["text"], field,
                                   conditions, source["source_id"]], sort_keys=True)
            result.append({"fact_id": hashlib.sha256(identity.encode()).hexdigest()[:24],
                           "text": fact["text"], "source_id": source["source_id"],
                           "entity_id": fact["vehicle_id"],
                           "conditions": [detail("field", field), *conditions]})
        return result

    def execute(self, frame, message, slots):
        checked = validate_planner_frame(frame, message=message, slots=slots,
                                         catalog_ids=set(self.data.by_id))
        trusted, bundles = {}, []
        for unit in checked["question_units"]:
            facts, missing = [], []
            error = None
            policy_status = None
            op, ids, field = unit["operation"], unit["entity_ids"], unit["field"]
            if unit["negated"] and op in {"recommend", "list"}:
                missing.append("Yêu cầu phủ định không kích hoạt danh sách/gợi ý.")
            elif op in {'minimum', 'maximum'}:
                candidates = [self.data.by_id[i] for i in ids] if ids else self.data.vehicles
                priced = []
                for vehicle in candidates:
                    if vehicle.get('status') != 'active':
                        continue
                    row = self._lookup(vehicle, 'price_vnd', unit['conditions'], slots)
                    if row and not slots.get('location') and any(
                            c['field'] == 'location' and c['value'] != 'national' for c in row[1]):
                        continue
                    if row and math.isfinite(row[0].get('number', 0)) and row[0].get('number', 0) > 0:
                        priced.append(row)
                if priced:
                    choose = min if op == 'minimum' else max
                    target = choose(row[0]['number'] for row in priced)
                    for row in priced:
                        if row[0]['number'] == target:
                            row[1].extend([detail('selection', op),
                                           detail('verified_price_models', len(priced), 'count')])
                            facts.extend(self._facts(row, 'price_vnd'))
                else:
                    missing.append('Chưa có giá cùng điều kiện đủ nguồn để xác định mức thấp nhất/cao nhất.')
            elif op == 'recommend' and slots.get('price_context') == 'installment':
                profile = {**slots.get('session_profile', {})}
                for key in ('monthly_income_vnd', 'down_payment_vnd', 'monthly_payment_limit_vnd', 'term_months'):
                    if slots.get(key) is not None:
                        profile[key] = slots[key]
                mapping = {'monthly_income': 'monthly_income_vnd', 'down_payment': 'down_payment_vnd',
                           'monthly_payment_limit': 'monthly_payment_limit_vnd'}
                for condition in unit['conditions']:
                    if condition['field'] in mapping:
                        profile[mapping[condition['field']]] = condition['value']
                targets = ids or slots.get('vehicles', [])
                ident = targets[0] if len(targets) == 1 else None
                items, policy_status = installment_advice(self.data, ident, profile, slots.get('location'))
                for index, item in enumerate(items):
                    if item['sources']:
                        fact = {'id': f'{ident}:installment:{index}', 'text': item['text'],
                                'vehicle_id': ident, 'sources': item['sources']}
                        facts.extend(self._facts((fact, [
                            {k: c[k] for k in ('field', 'operator', 'value', 'unit')}
                            for c in unit['conditions']]), 'installment_policy'))
                    else:
                        missing.append(item['text'])
            elif op == "recommend":
                ceiling, comparison, error = purchase_ceiling(slots, unit["conditions"])
                if error:
                    missing.append(error)
                else:
                    selected = {c["field"]: c["value"] for c in unit["conditions"]}
                    count = selected.get("battery_count", slots.get("battery_count"))
                    for pick in self.data.budget_prices(ceiling, comparison, slots.get("location"),
                                                       ids or slots.get('session_recommendation_ids', []), count):
                        price_slots = {**slots, "price_type": "purchase_with_battery",
                                       "price_context": "catalog_purchase"}
                        row = self._lookup(self.data.by_id[pick["vehicle_id"]], "price_vnd", [], price_slots)
                        if row:
                            row[1].append({"field": "purchase_budget", "operator": comparison,
                                           "value": ceiling, "unit": "vnd"})
                            facts.extend(self._facts(row, "price_vnd"))
                    if not facts:
                        missing.append("Không tìm thấy xe có giá mua gồm pin đã xác minh trong ngân sách này.")
            elif field == 'safety':
                missing.append('Data v4 chưa có chứng cứ trực tiếp đủ để xác nhận yêu cầu an toàn này.')
            elif not ids and op != "list":
                missing.append("Bạn đang hỏi mẫu xe nào?")
            elif op == "list":
                vehicles = ([v for ident in ids for v in self.data.name_prefix_models(ident)]
                            if ids else self.data.vehicles)
                filters = unit["conditions"]
                targets = {"battery_count": "range_km", "price_type": "price_vnd",
                           "charge_type": "charging_hours"}
                if any(c["field"] not in set(ATTRIBUTES) | {"price_vnd", "range_km", "charging_hours"} |
                       set(targets) for c in filters):
                    missing.append("Bộ lọc catalog này chưa được hỗ trợ.")
                else:
                    for vehicle in sorted({v["vehicle_id"]: v for v in vehicles}.values(), key=lambda v: v["vehicle_id"]):
                        filtered = []
                        for target in sorted({targets.get(c["field"], c["field"]) for c in filters}):
                            selected = [c for c in filters if targets.get(c["field"], c["field"]) == target]
                            row = self._lookup(vehicle, target, selected, slots)
                            if not row:
                                break
                            filtered.extend(self._facts(row, target))
                        else:
                            if filters:
                                facts.extend(filtered)
                                continue
                            anchor = self.data.fact(vehicle["name"], vehicle.get("license_requirement"),
                                                    vehicle["vehicle_id"], "catalog")
                            if anchor:
                                facts.extend(self._facts((anchor, []), "catalog"))
                            else:
                                missing.append(f"Thiếu nguồn xác nhận catalog {vehicle['vehicle_id']}.")
            else:
                fields = [field] if field else ["price_vnd", "range_km", "charging_hours"]
                for requested in fields:
                    rows = [self._lookup(self.data.by_id[ident], requested,
                                         unit["conditions"], slots) for ident in ids]
                    if op == "compare" and (any(row is None for row in rows) or
                            any(row[1] != rows[0][1] for row in rows if row)):
                        missing.append(f"Thiếu cặp fact {requested} cùng điều kiện.")
                        continue
                    for ident, row in zip(ids, rows):
                        if row:
                            facts.extend(self._facts(row, requested))
                        else:
                            missing.append(f"Không có fact {requested} đúng điều kiện cho {ident}.")
            facts = list({f["fact_id"]: f for f in facts}.values())
            if not facts and not missing:
                missing.append("Không có chứng cứ đủ mạnh cho yêu cầu này.")
            status = ("partial" if missing else "grounded") if facts else (
                "needs_info" if (op == "recommend" and error is not None) or
                  (not ids and op not in {"list", "recommend", "minimum", "maximum"} and field != 'safety') else "no_evidence")
            if policy_status is not None:
                status = policy_status
            bundle = {"status": status, "facts": facts, "missing": missing}
            trusted.update({f["fact_id"]: f for f in facts})
            validate_evidence_bundle(bundle, trusted_facts=trusted)
            bundles.append(bundle)
        return bundles
