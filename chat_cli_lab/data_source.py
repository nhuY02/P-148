"""Read-only access to P-148 Data v4. No imports from the application."""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from settings import integer, number


def fold(text: str) -> str:
    text = text.lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn")


def tokens(text: str) -> set[str]:
    stop = {"xe", "nay", "co", "khong", "la", "cua", "toi", "bao", "nhieu",
            "cho", "voi", "duoc", "va", "mot", "nhung", "ve", "the", "nao"}
    return set(re.findall(r"[a-z0-9]+", fold(text))) - stop


def value(field):
    return field.get("value") if isinstance(field, dict) else field


def current(start: str | None, end: str | None, today: date | None = None) -> bool:
    today = today or date.today()
    return (not start or date.fromisoformat(start) <= today) and (
        not end or today <= date.fromisoformat(end))


class DataSource:
    def __init__(self, root: Path):
        self.root = root.resolve()
        files = ["structured/vehicles.json", "policies/policies.json",
                 "rag/processed/rag_chunks.jsonl", "sources/source_registry.json",
                 "rules/source_of_truth.json", "structured/energy_profiles.json"]
        digest = hashlib.sha256()
        for name in files:
            path = self.root / name
            if not path.is_file():
                raise FileNotFoundError(f"Thiếu Data v4: {path}")
            digest.update(name.encode())
            digest.update(path.read_bytes())
        self.fingerprint = digest.hexdigest()
        self.energy_profiles = json.loads((self.root / files[5]).read_text(encoding="utf-8"))["profiles"]
        vehicle_data = json.loads((self.root / files[0]).read_text(encoding="utf-8"))
        self.vehicles = vehicle_data["vehicles"]
        self.by_id = {v["vehicle_id"]: v for v in self.vehicles}
        self.sources = {s["source_id"]: s for s in json.loads(
            (self.root / files[3]).read_text(encoding="utf-8"))["sources"]}
        self.policies = json.loads((self.root / files[1]).read_text(encoding="utf-8"))["policies"]
        self.rag = [json.loads(line) for line in (self.root / files[2]).read_text(
            encoding="utf-8").splitlines() if line.strip()]
        self.aliases = sorted(((fold(alias), v["vehicle_id"])
                               for v in self.vehicles
                               for alias in {v["name"], v["vehicle_id"].replace("vinfast-", "").replace("-", " ")}),
                              key=lambda x: len(x[0]), reverse=True)

    def vehicles_in(self, text: str) -> list[str]:
        """Find all catalog entities in mention order, preferring longer aliases."""
        normalized = fold(text)
        spans: list[tuple[int, int, str]] = []
        for alias, vehicle_id in self.aliases:
            for match in re.finditer(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])",
                                     normalized):
                if not any(match.start() < end and match.end() > start
                           for start, end, _ in spans):
                    spans.append((match.start(), match.end(), vehicle_id))
        spans.sort(key=lambda item: item[0])
        return list(dict.fromkeys(vehicle_id for _, _, vehicle_id in spans))

    def vehicle_in(self, text: str) -> str | None:
        found = self.vehicles_in(text)
        return found[0] if found else None

    def name_prefix_models(self, vehicle_id: str) -> list[dict]:
        """Active catalog models whose names equal or extend the named model."""
        base = self.by_id.get(vehicle_id)
        if base is None:
            return []
        prefix = fold(base["name"])
        matches = [vehicle for vehicle in self.vehicles
                   if vehicle.get("status") == "active"
                   and (fold(vehicle["name"]) == prefix
                        or fold(vehicle["name"]).startswith(prefix + " "))]
        return sorted(matches, key=lambda vehicle: fold(vehicle["name"]))

    def cite(self, source_id: str, level: str | None = None) -> dict:
        item = self.sources.get(source_id, {})
        return {"source_id": source_id, "title": item.get("title") or source_id,
                "url": item.get("url"), "evidence_level": level or item.get("source_type")}

    def fact(self, label: str, field: dict | None, vehicle_id: str, fact_id: str) -> dict | None:
        if not isinstance(field, dict) or value(field) is None:
            return None
        prov = field.get("provenance") or {}
        if prov.get("evidence_level") == "unknown":
            return None
        source_id = prov.get("source_id")
        if not source_id or source_id not in self.sources:
            return None
        if not current(prov.get("effective_from"), prov.get("effective_to")):
            return None
        return {"id": f"{vehicle_id}:{fact_id}", "vehicle_id": vehicle_id, "text": label,
                "sources": [self.cite(source_id, prov.get("evidence_level"))]}

    def price(self, vehicle: dict, price_type: str = "purchase_with_battery",
              location: str | None = None,
              context: str = "catalog_purchase") -> dict | None:
        offers = [o for o in vehicle.get("pricing", {}).get("offers", [])
                  if o.get("price_type") == price_type
                  and o.get("price_context", "catalog_purchase") == context
                  and (location is None or fold(str(o.get("location") or o.get("region") or "")) == fold(location))
                  and current(o.get("effective_from"), o.get("effective_to"))
                  and isinstance(value(o.get("amount_vnd")), (int, float))]
        if len(offers) != 1:
            return None  # Ambiguous price must not silently pick an offer.
        amount = offers[0]["amount_vnd"]
        label = "giá xe chưa gồm pin" if price_type == "vehicle_without_battery" else "giá mua gồm pin"
        fact = self.fact(f"{vehicle['name']}: {label} {value(amount):,.0f} VNĐ",
                         amount, vehicle["vehicle_id"], "price")
        if fact:
            fact["number"] = value(amount)
            fact["offer_id"] = offers[0]["offer_id"]
            fact["id"] = f"{vehicle['vehicle_id']}:price:{price_type}"
        return fact

    def range(self, vehicle: dict, battery_count: int | None = None) -> dict | None:
        count = (battery_count if battery_count is not None else
                 value(vehicle.get("battery_system", {}).get("commercial_default_count")))
        rows = [r for r in vehicle.get("ranges", [])
                if value(r.get("battery_count")) == count and value(r.get("range_km")) is not None]
        if len(rows) != 1:
            return None
        row = rows[0]
        fact = self.fact(f"{vehicle['name']}: tầm hoạt động công bố {value(row['range_km']):g} km "
                         f"(cấu hình {count} pin; không cam kết quãng đường thực tế)",
                         row["range_km"], vehicle["vehicle_id"], "range")
        if fact:
            fact["number"] = value(row["range_km"])
            fact["config_id"] = row["config_id"]
        return fact

    def charging(self, vehicle: dict, charge_type: str = "standard",
                 ask_support: bool = False, method: str | None = None) -> dict | None:
        fields = vehicle.get("charging", {})
        if charge_type == "fast":
            if not ask_support:
                # A matching fast-duration fact may appear in a later catalog.
                # Never substitute the standard duration for it.
                if method not in (None, "DC"):
                    return None
                duration = fields.get("fast_dc_charge_hours")
                if value(duration) is None:
                    return None
                return self.fact(f"{vehicle['name']}: thời gian sạc nhanh DC công bố "
                                 f"{value(duration):g} giờ.", duration,
                                 vehicle["vehicle_id"], "fast_dc_charging")
            if method not in (None, "DC"):
                return None
            support = fields.get("fast_dc_charge_supported")
            verified = value(support)
            if not isinstance(verified, bool):
                return None
            label = "có hỗ trợ" if verified else "không hỗ trợ"
            return self.fact(f"{vehicle['name']}: {label} sạc nhanh DC",
                             support, vehicle["vehicle_id"], "fast_charge_support")
        field = fields.get("standard_charge_hours")
        if value(field) is None:
            return None
        return self.fact(f"{vehicle['name']}: thời gian sạc tiêu chuẩn công bố "
                         f"{value(field):g} giờ (điều kiện sạc theo Data v4)",
                         field, vehicle["vehicle_id"], "standard_charging")
    def feature_fact(self, vehicle: dict, feature: str) -> dict | None:
        field = vehicle.get("features", {}).get(feature)
        if not isinstance(field, dict) or field.get("status") not in {"supported", "not_supported"}:
            return None
        supported = field["status"] == "supported"
        label = {"usb_charging": "cổng sạc USB", "reverse": "số lùi",
                 "auto_hold": "giữ phanh tự động",
                 "side_stand_sensor": "cảm biến chân chống",
                 "pedals": "bàn đạp"}.get(feature, feature.replace("_", " "))
        text = f"{vehicle['name']}: {'có' if supported else 'không có'} {label}."
        return self.fact(text, {"value": supported, "provenance": field.get("provenance")},
                         vehicle["vehicle_id"], f"feature:{feature}")

    def attribute_fact(self, vehicle: dict, attribute: str) -> dict | None:
        metadata = {
            "max_speed_kmh": ("performance", "tốc độ tối đa", "km/h"),
            "max_motor_power_w": ("performance", "công suất động cơ tối đa", "W"),
            "seat_height_mm": ("utility", "chiều cao yên", "mm"),
            "storage_liters": ("utility", "dung tích cốp", "lít"),
            "payload_kg": ("utility", "tải trọng", "kg"),
            "vehicle_weight_kg": ("utility", "trọng lượng xe", "kg"),
            "chemistry": ("battery_system", "loại pin", ""),
        }
        if attribute not in metadata:
            return None
        section, label, unit = metadata[attribute]
        field = vehicle.get(section, {}).get(attribute)
        if value(field) is None:
            return None
        amount = value(field)
        displayed = f"{amount:g}" if isinstance(amount, (int, float)) else str(amount)
        suffix = f" {unit}" if unit else ""
        fact = self.fact(f"{vehicle['name']}: {label} {displayed}{suffix}.",
                         field, vehicle["vehicle_id"], f"attribute:{attribute}")
        if fact and isinstance(amount, (int, float)) and not isinstance(amount, bool):
            fact["number"] = amount
        return fact

    def _policy_sources(self, policy: dict) -> list[dict]:
        return [self.cite(source_id) for source_id in policy.get("source_refs", [])
                if source_id in self.sources]

    def policy_fact(self, topic: str, vehicle: dict, battery_count: int | None = None) -> dict | None:
        battery = vehicle.get("battery_system", {})
        if topic == "rental":
            capability = battery.get("battery_rental_supported")
            if value(capability) is False:
                return self.fact(f"{vehicle['name']}: không hỗ trợ thuê pin theo cấu hình đã xác minh.",
                                 capability, vehicle["vehicle_id"], "rental_support")
            if value(capability) is not True:
                return None
            rows = [p for p in self.policies if p.get("policy_type") == "battery_rental"
                    and current(p.get("effective_from"), p.get("effective_to"))]
            if len(rows) != 1:
                return None
            policy = rows[0]
            fees = policy.get("monthly_fees_vnd") or {}
            selected = ({str(battery_count): fees.get(str(battery_count))} if battery_count
                        else fees)
            parts = [f"{count} pin {amount:,.0f} VNĐ/tháng" for count, amount in selected.items()
                     if isinstance(amount, (int, float))]
            sources = self._policy_sources(policy)
            if not parts or not sources:
                return None
            return {"id": f"{vehicle['vehicle_id']}:policy:{policy['policy_id']}",
                    "vehicle_id": vehicle["vehicle_id"],
                    "text": f"{vehicle['name']}: phí thuê pin " + "; ".join(parts) +
                            " (giá mua xe tách riêng).", "sources": sources}
        if topic == "swap_support":
            field = battery.get("battery_swap_supported")
            if not isinstance(value(field), bool):
                return None
            text = f"{vehicle['name']}: {'có' if value(field) else 'không'} hỗ trợ đổi pin."
            return self.fact(text, field, vehicle["vehicle_id"], "swap_support")
        if topic == "maintenance":
            rows = [p for p in self.policies if p.get("policy_type") == "maintenance"
                    and current(p.get("effective_from"), p.get("effective_to"))]
            if len(rows) != 1:
                return None
            row = rows[0]
            schedule = row.get("schedule") or {}
            sources = self._policy_sources(row)
            if not schedule.get("first") or not schedule.get("recurring") or not sources:
                return None
            return {"id": f"{vehicle['vehicle_id']}:policy:{row['policy_id']}",
                    "vehicle_id": vehicle["vehicle_id"],
                    "text": f"{vehicle['name']}: bảo dưỡng lần đầu {schedule['first']}; "
                            f"định kỳ {schedule['recurring']}. Xem sổ tay mẫu xe khi có khác biệt.",
                    "sources": sources}
        if topic == "warranty":
            chemistry = value(battery.get("chemistry"))
            rows = [p for p in self.policies if p.get("policy_type") == "warranty"
                    and current(p.get("effective_from"), p.get("effective_to"))
                    and p.get("applicability", {}).get("vehicle_id") in (None, vehicle["vehicle_id"])
                    and p.get("applicability", {}).get("battery_chemistry") in (None, chemistry)]
            rows.sort(key=lambda p: p.get("applicability", {}).get("vehicle_id") == vehicle["vehicle_id"],
                      reverse=True)
            if not rows:
                return None
            row = rows[0]
            sources = self._policy_sources(row)
            if not sources:
                return None
            vehicle_years = row.get("vehicle_warranty_years")
            battery_years = row.get("battery_warranty_years")
            if not isinstance(vehicle_years, (int, float)) or not isinstance(battery_years, (int, float)):
                return None
            condition = row.get("applicability", {}).get("invoice_from")
            prefix = (f"Theo chính sách áp dụng cho hóa đơn từ {condition}: " if condition else "")
            return {"id": f"{vehicle['vehicle_id']}:policy:{row['policy_id']}",
                    "vehicle_id": vehicle["vehicle_id"],
                    "text": f"{vehicle['name']}: {prefix}bảo hành xe {vehicle_years:g} năm, "
                            f"pin {battery_years:g} năm.", "sources": sources}
        return None
    def related(self, query: str, vehicle_id: str | None, limit: int = 2) -> list[dict]:
        wanted = tokens(query)
        if vehicle_id and vehicle_id in self.by_id:
            wanted -= tokens(self.by_id[vehicle_id]["name"])
        if not wanted:
            return []
        found = []
        for row in self.rag:
            if row.get("vehicle_id") not in (None, vehicle_id):
                continue
            if row.get("vehicle_id") and not vehicle_id:
                continue
            if not current(row.get("effective_from"), row.get("effective_to")):
                continue
            if vehicle_id and row.get("requires_capability"):
                caps = self.by_id[vehicle_id].get("battery_system", {})
                if any(value(caps.get(k)) != expected
                       for k, expected in row["requires_capability"].items()):
                    continue
            overlap = wanted & tokens(row.get("topic", "") + " " + row.get("text", ""))
            if len(overlap) < 1:
                continue
            source_ids = [s for s in row.get("source_ids", []) if s in self.sources]
            if not source_ids:
                continue
            # Keep the whole qualification/negation, never cut a safety caveat.
            snippet = re.sub(r"\s+", " ", row.get("text", "")).strip()
            found.append((len(overlap) + (2 if row.get("vehicle_id") else 0),
                          {"id": row["chunk_id"], "text": snippet,
                           "sources": [self.cite(s, row.get("evidence_level")) for s in source_ids],
                           "path": row.get("path")}))
        found.sort(key=lambda item: (-item[0], item[1]["id"]))
        return [row for _, row in found[:limit]]

    def recommend(self, profile: dict, price_sensitive: bool = False) -> list[dict]:
        if type(profile.get("budget_vnd")) is not int or profile["budget_vnd"] <= 0:
            return []
        eligible = []
        for v in self.vehicles:
            if v.get("status") != "active":
                continue
            price, distance = self.price(v), self.range(v)
            if price is None or distance is None:
                continue
            budget = profile.get("budget_vnd")
            daily = profile.get("daily_km")
            if budget is not None and price["number"] > budget:
                continue
            if daily is not None and distance["number"] < number("P148_RECOMMEND_RANGE_FACTOR", 1.3, 1.0, 3.0) * daily:
                continue
            student = profile.get("student") is True
            school = student and v.get("segment") == "school_urban"
            key = (0 if school else 1, price["number"]) if student and not price_sensitive else (
                price["number"],)
            eligible.append((key, {"vehicle_id": v["vehicle_id"], "name": v["name"],
                                   "price": price, "range": distance}))
        eligible.sort(key=lambda row: (row[0], row[1]["vehicle_id"]))
        return [row for _, row in eligible[:integer("P148_RECOMMEND_MAX_RESULTS", 3, 1, 10)]]

    def budget_prices(self, ceiling: int, comparison: str = "<=", location: str | None = None,
                      entity_ids=(), battery_count: int | None = None):
        if type(ceiling) is not int or ceiling <= 0 or comparison not in {"<", "<="}:
            raise ValueError("Positive integer purchase ceiling and upper-bound operator required")
        rows = []
        for vehicle in self.vehicles:
            if vehicle.get("status") != "active":
                continue
            if entity_ids and vehicle["vehicle_id"] not in entity_ids:
                continue
            price = self.price(vehicle, "purchase_with_battery", location, "catalog_purchase")
            if price and battery_count is not None:
                offer = next(o for o in vehicle["pricing"]["offers"] if o["offer_id"] == price["offer_id"])
                if value(offer.get("included_battery_count")) != battery_count:
                    continue
            if (price and type(price["number"]) is int and price["number"] > 0
                    and (price["number"] < ceiling if comparison == "<" else price["number"] <= ceiling)):
                rows.append({"vehicle_id": vehicle["vehicle_id"], "price": price})
        rows.sort(key=lambda row: (row["price"]["number"], row["vehicle_id"]))
        return rows[:integer("P148_RECOMMEND_MAX_RESULTS", 3, 1, 10)]








