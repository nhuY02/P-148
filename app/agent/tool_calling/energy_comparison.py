"""Conversational energy estimates; no gasoline-model catalog or invented specs."""
import math
import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from app.input_validation import LIMITS

from app.tools import catalog, calculations
from app.tools.cost_calculator import _load_inputs, calculate_operating_cost


class EnergyComparisonInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    model_name: str | None = Field(None, max_length=200)
    configuration_id: str | None = Field(None, max_length=80)
    comparison_basis: Literal["customer", "reference"] | None = None
    price_mode: Literal["provided", "reference"] | None = None
    gasoline_model_name: str | None = Field(None, max_length=120, description="User's gasoline model label only; no verified gasoline model specs exist here.")
    daily_distance_km: float | None = Field(None, gt=0, le=LIMITS["daily_km_max"])
    km_per_month: float | None = Field(None, gt=0, le=LIMITS["monthly_km_max"])
    days_per_month: int | None = Field(None, ge=1, le=31)
    charging_mode: Literal["home", "public"] | None = None
    electricity_vnd_kwh: float | None = Field(None, gt=0, le=LIMITS["electricity_price_max"])
    gasoline_vnd_liter: float | None = Field(None, gt=0, le=LIMITS["gasoline_price_max"])
    gasoline_liter_per_100km: float | None = Field(None, gt=0, le=LIMITS["gas_consumption_max"])
    gasoline_spend_vnd: float | None = Field(None, gt=0, le=100000000)
    gasoline_distance_km: float | None = Field(None, gt=0, le=100000)


NUMERIC_FIELDS = {k for k, f in EnergyComparisonInput.model_fields.items()
                  if k in {"daily_distance_km", "km_per_month", "days_per_month", "electricity_vnd_kwh",
                           "gasoline_vnd_liter", "gasoline_liter_per_100km", "gasoline_spend_vnd", "gasoline_distance_km"}}


def actions_for_comparison(result):
    if not result:
        return []
    missing = result.get("missing")
    if missing == "comparison_basis":
        return [{"action_id": "energy-reference", "label": "Dùng giả định tham khảo", "action_type": "send_message",
                 "prompt": "So sánh chi phí năng lượng theo giả định tiêu hao xe xăng tham khảo."},
                {"action_id": "energy-customer", "label": "Dùng xe đang đi", "action_type": "send_message",
                 "prompt": "Tôi muốn so sánh chi phí với xe xăng đang dùng."}]
    if missing in {"gasoline_price", "electricity_price"}:
        return [{"action_id": "energy-prices", "label": "Dùng giá tham chiếu", "action_type": "send_message",
                 "prompt": "Tôi chọn dùng giá tham chiếu có ngày để mô phỏng, không coi là giá hiện hành."}]
    return []


def grounded_arguments(raw, old, message):
    """Numeric tool proposals are not customer evidence. Keep supplied values only."""
    from app.guardrails import _numeric_values
    texts = [h["content"] for h in old.history if h.get("role") == "user"] + [message]
    text = catalog.plain(" ".join(texts))
    numbers = _numeric_values(text)
    for match in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(nghin|ngan|k|trieu|tr|cu)\b", text):
        numbers.append(float(match[1].replace(",", ".")) * (1000000 if match[2] in {"trieu", "tr", "cu"} else 1000))
    result = {k: v for k, v in raw.items() if v is not None}
    for key in NUMERIC_FIELDS & result.keys():
        if not any(math.isclose(float(result[key]), n, rel_tol=1e-9) for n in numbers):
            result.pop(key)
    if "gasoline_liter_per_100km" in result:
        consumptions = [float(m[1].replace(",", ".")) for m in re.finditer(
            r"(\d+(?:[.,]\d+)?)\s*(?:lit|l)\s*(?:/|cho|tren|moi)?\s*(?:100|mot tram)\s*km", text)]
        if not any(math.isclose(result["gasoline_liter_per_100km"], n, rel_tol=1e-9) for n in consumptions):
            result.pop("gasoline_liter_per_100km")
    if result.get("comparison_basis") == "reference" and not any(x in text for x in ("tham khao", "gia dinh", "reference")):
        result.pop("comparison_basis")
    if result.get("price_mode") == "reference" and not any(x in text for x in ("gia tham chieu", "gia tham khao", "gia gia dinh", "gia cu")):
        result.pop("price_mode")
    return result


def merge_draft(previous, incoming):
    draft = {k: v for k, v in previous.items() if k in EnergyComparisonInput.model_fields}
    incoming = {k: v for k, v in incoming.items() if v is not None}
    if incoming.get("model_name") and incoming["model_name"] != draft.get("model_name"):
        draft.pop("configuration_id", None)
    if incoming.get("comparison_basis") and incoming["comparison_basis"] != draft.get("comparison_basis"):
        for key in ("gasoline_liter_per_100km", "gasoline_spend_vnd", "gasoline_distance_km", "gasoline_model_name"):
            draft.pop(key, None)
    if "daily_distance_km" in incoming:
        draft.pop("km_per_month", None)
    elif "km_per_month" in incoming:
        draft.pop("daily_distance_km", None)
    return {**draft, **incoming}


def prepare_comparison(**kwargs):
    draft = EnergyComparisonInput.model_validate(kwargs).model_dump(exclude_none=True)
    source = {"file": "app/agent/tool_calling/energy_comparison.py", "record_id": "energy_comparison_scope"}
    context = {"source": source, "consumption_distance_basis_km": 100,
               "scope": "energy cost only; not total ownership or model superiority"}
    def need(field, question):
        return {"status": "needs_input", "energy_draft": draft, "missing": field,
                "verified_context": context, "reply": question}

    if not draft.get("model_name"):
        return need("model_name", "Chị muốn so sánh chi phí năng lượng của mẫu xe điện nào với xe xăng?")
    lookup = calculations._vehicle(draft["model_name"])
    if lookup.status.value != "success":
        return need("model_name", "Em chưa xác định được đúng mẫu xe điện trong danh mục xe. Chị cho em tên mẫu xe đầy đủ nhé?")
    vehicle = lookup.data
    name = vehicle.name
    context.update({"model_name": name, "source": vehicle.facts["name"].source.model_dump(mode="json")})
    draft["model_name"] = name
    profile = calculations._energy_profile(vehicle, draft.get("configuration_id"))
    if not profile:
        return need("configuration_id", f"Mẫu {name} chưa có hồ sơ năng lượng phù hợp cấu hình đang chọn. Chị muốn dùng cấu hình pin nào?")
    energy, energy_source = profile
    context.update({"energy_profile": energy, "sources": [energy_source.model_dump(mode="json")]})
    draft["configuration_id"] = energy["configuration_id"]
    if not draft.get("comparison_basis"):
        if draft.get("gasoline_liter_per_100km") or draft.get("gasoline_spend_vnd"):
            draft["comparison_basis"] = "customer"
        else:
            label = ("Em chưa có thông số đã xác minh của mẫu xe xăng chị nêu. "
                     if draft.get("gasoline_model_name") else "")
            return need("comparison_basis", label + f"Em có thể so sánh chi phí năng lượng với {name}. Chị muốn dùng mức tiêu hao xe đang đi, hay giả định tham khảo chung cho xe xăng?")
    own = draft["comparison_basis"] == "customer"
    spend, measured_km = draft.get("gasoline_spend_vnd"), draft.get("gasoline_distance_km")
    if own and not draft.get("gasoline_liter_per_100km") and not (spend and measured_km):
        return need("gasoline_consumption", "Xe xăng của chị thường tiêu thụ bao nhiêu lít mỗi trăm km? Chị cũng có thể cho em tiền xăng và quãng đường đi được tương ứng; em chưa có thông số đã xác minh của mẫu xe xăng này.")
    if not draft.get("daily_distance_km") and not draft.get("km_per_month"):
        return need("distance", "Chị thường đi khoảng bao nhiêu km mỗi ngày hoặc mỗi tháng?")
    if draft.get("daily_distance_km") and draft.get("km_per_month") and not math.isclose(
            draft["daily_distance_km"] * draft.get("days_per_month", 30), draft["km_per_month"], rel_tol=1e-6):
        return need("distance", "Quãng đường theo ngày và theo tháng đang chưa khớp. Chị muốn dùng mức theo ngày hay tổng quãng đường mỗi tháng để so sánh?")
    if not draft.get("charging_mode"):
        return need("charging_mode", "Chị chủ yếu sạc tại nhà hay tại trạm sạc công cộng?")
    dataset = _load_inputs()
    gas = dataset["gasoline"]
    snapshot = datetime.fromisoformat(gas["snapshot_verified_at"]).astimezone(UTC)
    stale = (datetime.now(UTC) - snapshot).total_seconds() > gas.get("refresh_policy", {}).get("max_age_hours", 24) * 3600
    reference_prices = draft.get("price_mode") == "reference"
    direct = spend / measured_km if own and spend and measured_km else None
    if direct is None and not draft.get("gasoline_vnd_liter") and stale and not reference_prices:
        return need("gasoline_price", "Giá xăng lưu trong dự án đã cũ. Chị cho em giá xăng đang áp dụng theo đồng/lít, hoặc chọn dùng giá tham chiếu có ngày để mô phỏng nhé?")
    if not draft.get("electricity_vnd_kwh") and not reference_prices:
        return need("electricity_price", "Giá điện hoặc giá sạc chị áp dụng là bao nhiêu đồng/kWh? Nếu chưa biết, chị có thể chọn dùng giá tham chiếu để mô phỏng.")
    days = draft.get("days_per_month", 30)
    daily = draft.get("daily_distance_km") or draft["km_per_month"] / days
    try:
        estimate = calculate_operating_cost(vehicle_id=vehicle.vehicle_id, configuration_id=energy["configuration_id"],
            daily_distance_km=daily, days_per_month=days, charging_mode=draft["charging_mode"],
            electricity_price_vnd_per_kwh=draft.get("electricity_vnd_kwh"),
            gasoline_price_vnd_per_liter=draft.get("gasoline_vnd_liter"),
            gas_consumption_l_per_100km=draft.get("gasoline_liter_per_100km") if own else None,
            gasoline_cost_vnd_per_km=direct, energy_inputs=dataset)
    except (ValueError, KeyError, OverflowError):
        return need("calculation", "Em chưa tính được với bộ đầu vào này. Thông tin đã được giữ; chị kiểm tra lại quãng đường, giá năng lượng và mức tiêu hao nhé.")
    estimate.update({"days_per_month": days, "battery_count": energy["battery_count"]})
    context.update({"estimate": estimate, "comparison_basis": draft["comparison_basis"]})
    if reference_prices and not draft.get("gasoline_vnd_liter") and direct is None:
        context["sources"].append({"file": "app/tools/cost_calculator.py", "record_id": "gasoline_snapshot"})
    if reference_prices and not draft.get("electricity_vnd_kwh"):
        context["sources"].append({"file": "app/tools/cost_calculator.py", "record_id": "electricity_reference"})
    f = lambda value: f"{value:,.0f}".replace(",", ".")
    delta = estimate["estimated_saving_per_month_vnd"]
    context["absolute_difference_vnd"] = abs(delta)
    conclusion = (f"Tiền năng lượng xe điện thấp hơn khoảng {f(delta)} đồng/tháng trong kịch bản này." if delta > 0 else
                  f"Tiền năng lượng xe điện cao hơn khoảng {f(-delta)} đồng/tháng trong kịch bản này." if delta < 0 else
                  "Tiền năng lượng hai bên bằng nhau sau khi làm tròn trong kịch bản này.")
    assumptions = []
    if not own:
        usage = dataset["assumptions"]["gas_scooter_consumption_l_per_100km"]["value"]
        context["reference_consumption_l_per_100km"] = usage
        assumptions.append(f"Xe xăng tham khảo giả định {usage:g} lít/100 km; không phải thông số của mẫu xe xăng cụ thể.")
    elif direct is not None:
        context["customer_measurement"] = {"spend_vnd": spend, "distance_km": measured_km}
        assumptions.append(f"Chi phí xe xăng theo khách cung cấp: {f(spend)} đồng cho {measured_km:g} km; không phải số đo đã xác minh độc lập.")
    else:
        context["customer_consumption"] = draft["gasoline_liter_per_100km"]
        assumptions.append(f"Mức tiêu hao xe xăng do khách cung cấp: {draft['gasoline_liter_per_100km']:g} lít/100 km; chưa xác minh độc lập.")
    if not draft.get("days_per_month") and draft.get("daily_distance_km"):
        assumptions.append("Quy đổi giả định sử dụng 30 ngày/tháng.")
    for item in estimate["assumptions"]:
        if item.get("name") in {"electricity_price_vnd_per_kwh", "gasoline_price_vnd_per_liter"}:
            unit = "đồng/kWh" if item["name"].startswith("electricity") else "đồng/lít"
            label = "Giá điện/sạc" if unit == "đồng/kWh" else "Giá xăng"
            suffix = "do khách cung cấp" if item["source"] == "user_input" else f"tham chiếu lưu ngày {item.get('verified_at')}, không phải giá hiện hành"
            assumptions.append(f"{label}: {f(item['value'])} {unit}, {suffix}.")
    reply = (f"Ước tính chi phí năng lượng với {name}, cấu hình {energy['battery_count']} pin, cùng quãng đường {f(estimate['monthly_distance_km'])} km/tháng:\n"
             f"- Tiền điện/sạc: {f(estimate['electricity_cost_per_month_vnd'])} đồng/tháng ({estimate['electricity_cost_per_km_vnd']:g} đồng/km).\n"
             f"- Tiền xăng: {f(estimate['gasoline_cost_per_month_vnd'])} đồng/tháng ({estimate['gasoline_cost_per_km_vnd']:g} đồng/km).\n"
             + conclusion + "\n\nGiả định và dữ liệu sử dụng:\n- " + "\n- ".join(assumptions)
             + "\n\nMức điện tiêu thụ là ước tính từ năng lượng pin và tầm chạy cùng cấu hình, có giả định hiệu suất sạc; điều kiện thực tế có thể khác. Chỉ so sánh tiền năng lượng, chưa gồm giá mua, bảo dưỡng, pin, khấu hao hoặc tổng chi phí sở hữu.")
    return {"status": "estimate", "energy_draft": draft, "verified_context": context,
            "model_name": name, "source": context["source"], "sources": context["sources"], "estimate": estimate, "reply": reply}
