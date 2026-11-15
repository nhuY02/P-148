import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, field_validator
from app.input_validation import LIMITS
from app.vehicle_names import model_name, resolve_vehicle

from app.config import get_settings
from app.tools.rag import search_policy_rag


ROOT = Path(__file__).resolve().parents[2]


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").replace(
        "đ", "d"
    )


def value(x):
    return x.get("value") if isinstance(x, dict) else x


@lru_cache
def catalog():
    return json.loads((ROOT / "data_v4/structured/vehicles.json").read_text(encoding="utf-8"))["vehicles"]


@lru_cache
def policies():
    return json.loads((ROOT / "data_v4/policies/policies.json").read_text(encoding="utf-8"))["policies"]


@lru_cache
def _source_registry():
    try:
        reg_file = ROOT / "data_v4/sources/source_registry.json"
        if reg_file.exists():
            return {
                s["source_id"]: s.get("url")
                for s in json.loads(reg_file.read_text(encoding="utf-8")).get("sources", [])
                if s.get("url")
            }
    except Exception:
        pass
    return {}


def vehicle_url(row):
    if not isinstance(row, dict):
        return None
    primary_id = row.get("source_summary", {}).get("primary_product_source_id")
    if primary_id:
        url = _source_registry().get(primary_id)
        if url:
            return url
    def _find(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "source_url" and isinstance(v, str) and v.startswith("http"):
                    return v
                res = _find(v)
                if res:
                    return res
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                res = _find(item)
                if res:
                    return res
        return None
    return _find(row)


def source(row):
    res = {"file": "data_v4/structured/vehicles.json", "id": row["vehicle_id"]}
    u = vehicle_url(row)
    if u:
        res["url"] = u
    return res


def price(row):
    for offer in row.get("pricing", {}).get("offers", []):
        if offer.get("price_type") == "purchase_with_battery":
            got = value(offer.get("amount_vnd"))
            if got is not None:
                return got
    return next(
        (
            value(x.get("amount_vnd"))
            for x in row.get("pricing", {}).get("offers", [])
            if value(x.get("amount_vnd")) is not None
        ),
        None,
    )


def range_km(row):
    ranges = row.get("ranges", [])
    selected = next((x for x in ranges if x.get("config_id") == "one_battery"), ranges[0] if ranges else {})
    return value(selected.get("range_km"))


def match(name):
    return resolve_vehicle(name, catalog())


class VehicleSearchInput(BaseModel):
    user_type: str | None = None
    budget_million: float | None = Field(None, ge=0, le=LIMITS["vehicle_price_max"] / 1_000_000, allow_inf_nan=False)
    daily_km: float | None = Field(None, ge=0, le=LIMITS["daily_km_max"], allow_inf_nan=False)
    color: str | None = None
    exclude_models: list[str] = Field(default_factory=list, max_length=10)
    limit: int = Field(3, ge=1, le=10)


class ModelInput(BaseModel):
    model_name: str


class CompareInput(BaseModel):
    models: list[str] = Field(min_length=2, max_length=10)

    @field_validator("models")
    @classmethod
    def unique_models(cls, values):
        normalized = [plain(value).strip() for value in values]
        if any(not value or len(value) > 200 for value in normalized) or len(set(normalized)) != len(normalized):
            raise ValueError("Vui lòng chọn các mẫu xe khác nhau, tên tối đa 200 ký tự.")
        return values


class InstallmentInput(BaseModel):
    model_name: str
    down_payment_pct: float | None = None
    months: int | None = None


class GasInput(BaseModel):
    model_name: str
    km_per_month: int = Field(gt=0, le=10000)


class LocationInput(BaseModel):
    location: str


class HandoffInput(BaseModel):
    reason: str
    summary: str
    intent: str


class ComplaintInput(BaseModel):
    model: str | None = None
    problem: str
    summary: str


def get_catalog_color_names() -> list[str]:
    """Return all unique color names from active catalog vehicles."""
    rows = [r for r in catalog() if r.get("status") == "active"]
    unique = set()
    for r in rows:
        cols = value(r.get("colors")) or []
        if isinstance(cols, str):
            cols = [cols]
        for c in cols:
            if c and c.strip():
                unique.add(c.strip())
    return sorted(list(unique))


def search_vehicles(user_type=None, budget_million=None, daily_km=None, limit=3, exclude_models=None, color=None, preferences=None, budget_mode="max"):
    rows = [r for r in catalog() if r.get("status") == "active"]
    if color and str(color).strip():
        c_plain = plain(str(color)).strip()
        def _has_color(r):
            cols = value(r.get("colors")) or []
            if isinstance(cols, str):
                cols = [cols]
            return any(c_plain in plain(c) for c in cols)
        color_matches = [r for r in rows if _has_color(r)]
        if color_matches:
            rows = color_matches
    excluded = {plain(name).strip() for name in (exclude_models or []) if name and name.strip()}
    def _is_excluded(v_name: str) -> bool:
        p = plain(v_name).strip()
        for ex in excluded:
            if p == ex or p.startswith(ex + " ") or p.startswith(ex + "-"):
                return True
        return False
    if excluded:
        rows = [r for r in rows if not _is_excluded(r["name"])]
    active_rows = list(rows)
    budget_below_min_catalog = False
    min_catalog_price_vnd = None
    all_prices = [price(r) for r in active_rows if price(r)]
    if all_prices:
        min_catalog_price_vnd = min(all_prices)

    loosened = False
    budget_vnd = budget_million * 1e6 if budget_million is not None else None

    if budget_vnd is not None:
        budget_matches = [r for r in rows if price(r) and price(r) <= budget_vnd]
        if budget_matches:
            rows = budget_matches
        else:
            # Try 20% relaxation
            relaxed_matches = [r for r in rows if price(r) and price(r) <= budget_vnd * 1.2]
            if relaxed_matches:
                rows = relaxed_matches
                loosened = True
            else:
                budget_below_min_catalog = True

    def _family(name):
        return plain(name).strip().split()[0]

    if budget_below_min_catalog:
        # User's budget is below the cheapest model in the catalog.
        # Suggest the lowest-priced models so the customer receives grounded, actionable options.
        sorted_cheapest = sorted(active_rows, key=lambda r: (price(r) or float("inf"), -(range_km(r) or 0)))
        selected_rows = []
        for r in sorted_cheapest:
            role = "Dòng xe có giá khởi điểm tiết kiệm nhất danh mục xe" if not selected_rows else "Lựa chọn tham khảo thêm"
            selected_rows.append((r, role))
            if len(selected_rows) >= limit:
                break

        result_vehicles = [
            {
                "name": r["name"],
                "price_vnd": price(r),
                "range_km": range_km(r),
                "suggestion_role": role,
                "url": vehicle_url(r),
                "source": source(r),
            }
            for r, role in selected_rows
        ]
        return {
            "vehicles": result_vehicles,
            "budget_below_min_catalog": True,
            "requested_budget_vnd": int(budget_vnd),
            "min_catalog_price_vnd": min_catalog_price_vnd,
            "budget_relaxed_20_percent": False,
            "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"},
        }

    preference_tags = set(preferences or [])
    def _fact_number(row, group, key):
        item = (row.get(group) or {}).get(key)
        got = value(item) if isinstance(item, dict) else item
        return got if isinstance(got, (int, float)) else None
    if preference_tags:
        if preference_tags & {"lightweight", "easy_to_handle"}:
            rows = sorted(rows, key=lambda r: _fact_number(r, "utility", "vehicle_weight_kg") or float("inf"))
        elif "low_seat" in preference_tags:
            rows = sorted(rows, key=lambda r: _fact_number(r, "utility", "seat_height_mm") or float("inf"))

    km_gap_notice = None
    if daily_km is not None and rows:
        km_matches = [r for r in rows if range_km(r) and range_km(r) >= daily_km]
        if km_matches:
            rows = km_matches
        else:
            # If no model in budget can meet daily_km on a single charge,
            # select the best-range models in budget and attach a note about range gap
            km_gap_notice = f"Các xe trong tầm ngân sách có tầm hoạt động tối đa thấp hơn {int(daily_km)} km/lần sạc; người dùng cần sạc bổ sung trong ngày hoặc cân nhắc dòng xe pin lớn hơn."

    if budget_million is not None and budget_mode == "near" and rows:
        selected_rows = [(row, "Giá gần ngân sách bạn cung cấp") for row in
                         sorted(rows, key=lambda row: abs((price(row) or 0) - budget_vnd))[:limit]]
        result_vehicles = [{
            "name": row["name"], "price_vnd": price(row), "range_km": range_km(row),
            "colors": value(row.get("colors")),
            "vehicle_weight_kg": _fact_number(row, "utility", "vehicle_weight_kg"),
            "seat_height_mm": _fact_number(row, "utility", "seat_height_mm"),
            "suggestion_role": role, "url": vehicle_url(row), "source": source(row),
        } for row, role in selected_rows]
    elif budget_million is not None and len(rows) > limit:
        sorted_by_price_desc = sorted(rows, key=lambda r: price(r) or 0, reverse=True)
        selected_rows = []
        used_families = set()

        # 1. Primary choice: highest price <= budget
        for r in sorted_by_price_desc:
            f = _family(r["name"])
            if f not in used_families:
                selected_rows.append((r, "Lựa chọn chính trong tầm ngân sách"))
                used_families.add(f)
                break

        # 2. Economy choice: ~60% - 85% of budget from a different family
        target_economy = budget_vnd * 0.70
        economy_candidates = [
            r for r in rows
            if _family(r["name"]) not in used_families and price(r) and price(r) <= budget_vnd * 0.85
        ]
        if economy_candidates:
            best_economy = min(economy_candidates, key=lambda r: abs((price(r) or 0) - target_economy))
            selected_rows.append((best_economy, "Phương án tiết kiệm chi phí"))
            used_families.add(_family(best_economy["name"]))

        # 3. Best range / endurance choice from a different family
        range_candidates = [r for r in rows if _family(r["name"]) not in used_families]
        if range_candidates:
            best_range = max(range_candidates, key=lambda r: (range_km(r) or 0, -(price(r) or 0)))
            selected_rows.append((best_range, "Lựa chọn tối ưu quãng đường / pin trâu"))
            used_families.add(_family(best_range["name"]))

        # Fill remaining if needed
        for r in sorted_by_price_desc:
            if len(selected_rows) >= limit:
                break
            if r not in [item[0] for item in selected_rows]:
                selected_rows.append((r, "Lựa chọn tham khảo thêm"))

        result_vehicles = [
            {
                "name": r["name"],
                "price_vnd": price(r),
                "range_km": range_km(r),
                "colors": value(r.get("colors")),
                "vehicle_weight_kg": _fact_number(r, "utility", "vehicle_weight_kg"),
                "seat_height_mm": _fact_number(r, "utility", "seat_height_mm"),
                "suggestion_role": role,
                "url": vehicle_url(r),
                "source": source(r),
            }
            for r, role in selected_rows[:limit]
        ]
    else:
        if preference_tags & {"lightweight", "easy_to_handle"}:
            rows = sorted(rows, key=lambda r: (_fact_number(r, "utility", "vehicle_weight_kg") or float("inf"), price(r) or float("inf")))
        elif "low_seat" in preference_tags:
            rows = sorted(rows, key=lambda r: (_fact_number(r, "utility", "seat_height_mm") or float("inf"), price(r) or float("inf")))
        else:
            rows = sorted(rows, key=lambda r: price(r) or float("inf"))
        rows = rows[:limit]
        result_vehicles = [
            {
                "name": r["name"],
                "price_vnd": price(r),
                "range_km": range_km(r),
                "colors": value(r.get("colors")),
                "vehicle_weight_kg": _fact_number(r, "utility", "vehicle_weight_kg"),
                "seat_height_mm": _fact_number(r, "utility", "seat_height_mm"),
                "url": vehicle_url(r),
                "source": source(r),
            }
            for r in rows
        ]

    if preference_tags & {"lightweight", "easy_to_handle"}:
        result_vehicles.sort(key=lambda item: item.get("vehicle_weight_kg") or float("inf"))
    elif "low_seat" in preference_tags:
        result_vehicles.sort(key=lambda item: item.get("seat_height_mm") or float("inf"))

    res = {
        "vehicles": result_vehicles,
        "matching_color": color,
        "budget_relaxed_20_percent": loosened,
        "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"},
    }
    if preference_tags:
        supported = preference_tags & {"lightweight", "easy_to_handle", "low_seat"}
        res["preferences_unranked"] = sorted(preference_tags - supported)
    if km_gap_notice:
        res["km_gap_notice"] = km_gap_notice
    return res


def get_vehicle(model_name):
    row, suggestions = match(model_name)
    if not row:
        return {
            "status": "ambiguous" if suggestions else "not_found",
            "suggestions": suggestions,
            "source": {"file": "data_v4/structured/vehicles.json", "id": "catalog"},
        }
    return {
        "status": "ok",
        "vehicle": {
            "name": row["name"],
            "price_vnd": price(row),
            "range_km": range_km(row),
            "max_speed_kmh": value(row.get("performance", {}).get("max_speed_kmh")),
            "colors": value(row.get("colors")),
            "license_requirement": value(row.get("license_requirement")),
            "registration_requirement": value(row.get("registration_requirement")),
            "warranty": row.get("policy_refs"),
            "url": vehicle_url(row),
            "raw": row,
        },
        "source": source(row),
    }


def compare_vehicles(models):
    rows = []
    ambiguities = []
    missing = []
    for name in models:
        r, suggestions = match(name)
        if r:
            rows.append(
                {
                    "name": r["name"],
                    "price_vnd": price(r),
                    "range_km": range_km(r),
                    "max_speed_kmh": value(r.get("performance", {}).get("max_speed_kmh")),
                    "url": vehicle_url(r),
                    "source": source(r),
                }
            )
        elif suggestions:
            ambiguities.append({"query": name, "candidates": suggestions})
        else:
            missing.append(name)
    return {
        "vehicles": rows,
        "missing_count": len(missing) + len(ambiguities),
        "not_found": missing,
        "ambiguous": ambiguities,
        "source": {"file": "data_v4/structured/vehicles.json", "id": "compare"},
    }


def get_battery_policy(model_name=None):
    rows = []
    for p in policies():
        if p.get("policy_type") in ("battery_rental", "battery_swap"):
            rows.append(
                {
                    "policy_id": p["policy_id"],
                    "policy_type": p["policy_type"],
                    "fees": p.get("monthly_fees_vnd") or p.get("swap_service_fee_vnd"),
                    "note": p.get("note"),
                    "source": {"file": "data_v4/policies/policies.json", "id": p["policy_id"]},
                }
            )
    return {"policies": rows, "source": {"file": "data_v4/policies/policies.json", "id": "battery-policies"}}


def estimate_installment(model_name, down_payment_pct=None, months=None):
    cfg = get_settings()
    from app.tools.calculations import estimate_installment as calculate

    return calculate(
        {
            "model_name": model_name,
            "down_payment_pct": down_payment_pct,
            "months": months,
            "apr": cfg.installments_apr,
        }
    ).model_dump(mode="json")


def compare_with_gasoline(model_name, km_per_month):
    from app.tools.calculations import compare_with_gasoline as calculate

    return calculate({"model_name": model_name, "km_per_month": km_per_month}).model_dump(mode="json")


def estimate_ownership_cost(model_name, battery_option, km_per_month, months):
    from app.tools.calculations import estimate_ownership_cost as calculate

    return calculate(
        {
            "model_name": model_name,
            "battery_option": battery_option,
            "km_per_month": km_per_month,
            "months": months,
        }
    ).model_dump(mode="json")


def find_showrooms(location=None):
    path = ROOT / "data_v4/operational/dealer_locations.json"
    if not path.exists():
        path = ROOT / "data/operational/dealer_locations.json"
    if not path.exists():
        return {
            "locations": [],
            "lookup_url": get_settings().showroom_directory_url,
            "source": {"file": "data_v4/operational/dealer_locations.json", "id": "missing"},
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data if isinstance(data, list) else data.get("locations", data.get("dealers", data.get("stores", [])))

    if not location or not str(location).strip():
        matched = [x for x in entries if x.get("active") is not False]
    else:
        loc_plain = plain(str(location).strip())
        matched = [
            x for x in entries
            if loc_plain in plain(str(x.get("address", "")))
            or loc_plain in plain(str(x.get("province_city", "")))
            or loc_plain in plain(str(x.get("name", "")))
            or loc_plain in plain(str(x))
        ]
        if not matched and loc_plain in ("hn", "ha noi", "thanh pho ha noi", "tp ha noi"):
            matched = [x for x in entries if "ha noi" in plain(str(x.get("province_city", "")))]

    return {
        "locations": matched[:5],
        "total_matched": len(matched),
        "searched_location": location,
        "lookup_url": data.get("source_url") or get_settings().showroom_directory_url,
        "source": {"file": "data_v4/operational/dealer_locations.json", "id": "dealers"},
    }


def get_warranty_policy():
    return [p for p in policies() if p.get("policy_type") == "warranty"]


def get_payment_process_info():
    """No canonical payment-process dataset is available in this repository."""
    return {"status": "unavailable", "reason": "canonical_payment_process_data_not_available"}


def get_catalog_colors(color_query=None):
    rows = [r for r in catalog() if r.get("status") == "active"]
    all_colors = {}
    for r in rows:
        cols = value(r.get("colors")) or []
        if isinstance(cols, str):
            cols = [cols]
        for c in cols:
            all_colors.setdefault(c, []).append(r["name"])

    palettes = {
        "neutral": {
            "title": "Tông trung tính & thanh lịch",
            "colors": ["Trắng Ngọc Trai", "Đen bóng", "Đen nhám", "Xám xi măng"],
            "models_sample": ["Evo", "Feliz", "Amio", "Viper", "Kinet"],
        },
        "vibrant": {
            "title": "Tông trẻ trung & nổi bật",
            "colors": ["Đỏ tươi", "Đỏ Đen", "Vàng Cát", "Xanh Ngọc"],
            "models_sample": ["Amio", "Feliz", "Flazz", "Viper"],
        },
        "trendy": {
            "title": "Tông thời thượng & cá tính",
            "colors": ["Xanh Oliu", "Xanh Rêu", "Xanh tím than", "Nâu Titanium", "Lavender Sữa"],
            "models_sample": ["Evo Lite Neo", "Feliz 2025", "Evo Grand Lite", "Evo Grand Premia"],
        },
    }

    matching_models = []
    if color_query:
        cq_plain = plain(color_query).strip()
        for c_name, models in all_colors.items():
            if cq_plain in plain(c_name):
                matching_models.extend(models)
        matching_models = sorted(list(set(matching_models)))

    return {
        "palettes": palettes,
        "matching_models": matching_models if color_query else None,
        "color_query": color_query,
        "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"},
    }


def get_catalog_overview():
    """Provides a consultative overview of VinFast electric motorbike model lines grouped by segments."""
    active = [row for row in catalog() if row.get("status") == "active"]
    groups = {}
    for row in active:
        root = model_name(row["name"]).split()[0]
        groups.setdefault(root, []).append(row["name"])
    segments = [
        {
            "segment_name": "Phân khúc học sinh - sinh viên (giá mềm, dễ tiếp cận, không cần bằng lái)",
            "models": ["Amio", "Amio S", "Amio S2", "ZGoo"],
            "summary": "Mức giá từ 11.600.000 đến 13.300.000 VND, tầm hoạt động 65 - 70 km, thiết kế nhỏ gọn, an toàn và dễ điều khiển.",
            "price_range_vnd": [11600000, 13300000],
            "range_km": [65, 70],
        },
        {
            "segment_name": "Phân khúc phổ thông & gia đình tiết kiệm (cân bằng chi phí, bền bỉ)",
            "models": ["Feliz 2025", "Feliz II", "Flazz", "Flazz Max"],
            "summary": "Mức giá từ 14.200.000 đến 26.000.000 VND, quãng đường từ 44 km đến 134 km, vận hành êm ái và cốp rộng.",
            "price_range_vnd": [14200000, 26000000],
            "range_km": [44, 134],
        },
        {
            "segment_name": "Phân khúc cao cấp & di chuyển đường dài (pin trâu, tốc độ cao, thiết kế thời thượng)",
            "models": ["Evo", "Evo Grand", "Evo Lite Neo", "Vero X", "Kinet", "Viper"],
            "summary": "Tầm hoạt động lên đến 134 - 145 km (hoặc hơn 260 km với 2 pin như Vero X), tốc độ tối đa 70 - 90 km/h, trang bị hiện đại.",
            "price_range_vnd": [14200000, 26000000, 39900000],
            "range_km": [134, 145, 260],
            "max_speed_kmh": [70, 90],
        },
    ]
    battery_overview = {
        "chemistries": [
            {"type": "LFP", "name": "Pin LFP (Lithium Iron Phosphate)", "description": "Trang bị trên đại đa số các dòng xe VinFast (Amio, ZGoo, Feliz, Flazz, Evo, Vero X, Viper, Kinet...). Độ an toàn cao, chống cháy nổ tốt và tuổi thọ bền bỉ qua hàng nghìn chu kỳ sạc."},
            {"type": "Ắc quy chì", "name": "Ắc quy chì nối tiếp (Lead-Acid)", "description": "Trang bị trên mẫu Evo Lite Neo."},
        ],
        "installation_types": [
            {"type": "Pin cố định", "description": "Pin gắn liền trên xe, sạc trực tiếp vào xe (các dòng học sinh như Amio, ZGoo...)."},
            {"type": "Pin tháo rời", "description": "Có thể tháo rời mang vào nhà hoặc chung cư sạc, hỗ trợ đổi pin nhanh tại trạm (Viper, Kyo, Evo, Kinet, Flazz Max, Feliz II, Evo Lite...)."},
            {"type": "Pin cố định kết hợp pin phụ tháo rời", "description": "Pin chính cố định, có thể lắp thêm pin phụ tháo rời để tăng quãng đường vượt 260 km (Feliz 2025, Evo Grand, Vero X, Flazz...)."},
        ],
        "pack_configurations": ["Cấu hình 1 pin (tầm hoạt động 65 - 145 km)", "Cấu hình 2 pin (tầm hoạt động mở rộng vượt 260 km)"],
        "ownership_options": ["Mua đứt pin kèm xe", "Thuê pin hàng tháng (1 pin: 175.000 đ/tháng, 2 pin: 300.000 đ/tháng)"],
    }
    links = {}
    for m in ("Amio", "ZGoo", "Feliz 2025", "Flazz", "Evo Grand", "Vero X", "Viper"):
        row, _ = match(m)
        if row:
            u = vehicle_url(row)
            if u:
                links[row["name"]] = u

    return {
        "overview": segments,
        "overview_kind": "representative_segments_not_complete_inventory",
        "model_groups": groups,
        "all_models": [{"name": row["name"], "vehicle_id": row["vehicle_id"]} for row in active],
        "battery_overview": battery_overview,
        "representative_links": links,
        "follow_up_guidance": "Bạn đang tìm xe để đi học, đi làm hay chở hàng (hoặc dự kiến mức ngân sách / quãng đường đi mỗi ngày khoảng bao nhiêu) để mình gợi ý mẫu phù hợp nhất với bạn nhé?",
        "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"},
    }


def get_cheapest_vehicles(limit=5):
    """Return catalog vehicles sorted ascending by price, with entry-tier definitions."""
    active = [r for r in catalog() if r.get("status") == "active"]
    sorted_v = sorted(active, key=lambda r: (price(r) or float("inf"), -(range_km(r) or 0)))
    cheapest = sorted_v[:limit]
    min_p = price(sorted_v[0]) if sorted_v else 0
    max_p = price(cheapest[-1]) if cheapest else 0
    return {
        "vehicles": [
            {
                "name": r["name"],
                "vehicle_id": r["vehicle_id"],
                "price_vnd": price(r),
                "price_million": round(price(r) / 1e6, 1) if price(r) else None,
                "range_km": range_km(r),
                "license_requirement": r.get("license_requirement"),
                "registration_requirement": r.get("registration_requirement"),
                "url": vehicle_url(r),
                "source": source(r),
            }
            for r in cheapest
        ],
        "min_catalog_price_vnd": min_p,
        "entry_tier_range_vnd": [min_p, max_p],
        "reference_threshold_vnd": 10000000,
        "reference_threshold_million": 10.0,
        "under_10m_available": False,
        "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"},
    }


