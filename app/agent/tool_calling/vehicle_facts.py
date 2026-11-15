"""Typed read-only vehicle facts and server-rendered answers from catalog data."""
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.tools import catalog
from .temporal import current_time, parse_date, display_date, assess_period

FactField = Literal["price", "range", "battery_capacity", "battery_type", "charge_time", "max_speed", "colors", "verification_date", "price_validity"]


class FactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str | None
    configuration: str | None
    price_basis: Literal["with_battery", "without_battery"]
    fields: list[FactField] = Field(min_length=1, max_length=9)


class FactLookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str
    configuration: str | None = None
    price_basis: Literal["with_battery", "without_battery"] = "with_battery"
    fields: list[FactField] = Field(min_length=1, max_length=9)


def lookup(model, fields, configuration=None, price_basis="with_battery"):
    # Battery and charging form one evidence bundle. Always include available
    # capacity, chemistry and standard charge time instead of randomly omitting
    # one when a conversational follow-up refers broadly to the battery.
    if set(fields) & {"battery_capacity", "battery_type", "charge_time"}:
        fields = list(dict.fromkeys([*fields, "battery_capacity", "battery_type", "charge_time"]))
    row, candidates = catalog.match(model)
    if row is None or row.get("status") != "active":
        return {"status": "needs_clarification", "candidates": candidates,
                "message": "Chị muốn hỏi mẫu xe nào trong danh mục" +
                           (": " + ", ".join(candidates) + "?" if candidates else "? Chị gửi lại tên xe giúp em nhé.")}
    configs = row.get("configurations", [])
    if configuration is None:
        configuration = next((c["config_id"] for c in configs if c["config_id"] == "one_battery"),
                             configs[0]["config_id"] if configs else None)
    config = next((c for c in configs if c["config_id"] == configuration), None)
    if config is None and configuration is not None:
        return {"status": "needs_clarification", "message": "Cấu hình này chưa được xác định trong danh mục xe. Chị chọn một cấu hình có dữ liệu của mẫu xe nhé.",
                "configurations": [c["config_id"] for c in configs]}
    config = config or {}
    count = catalog.value(config.get("battery_count"))
    distance = next((r.get("range_km") for r in row.get("ranges", []) if r.get("config_id") == configuration), None)
    offer_type = "purchase_with_battery" if price_basis == "with_battery" else "vehicle_without_battery"
    offer = next((o for o in row.get("pricing", {}).get("offers", []) if o.get("price_type") == offer_type
                  and (price_basis == "without_battery" or count is None or catalog.value(o.get("included_battery_count")) == count)), {})
    values = {
        "price": offer.get("amount_vnd"), "range": distance,
        "battery_capacity": config.get("total_energy_kwh"),
        "battery_type": row.get("battery_system", {}).get("chemistry"),
        "charge_time": row.get("charging", {}).get("standard_charge_hours"),
        "max_speed": row.get("performance", {}).get("max_speed_kmh"), "colors": row.get("colors"),
    }
    relevant = [values[field] for field in fields if field in values]
    if "verification_date" in fields or "price_validity" in fields:
        relevant.append(offer.get("amount_vnd"))
    captured_dates = sorted({fact["provenance"]["captured_at"] for fact in relevant
        if isinstance(fact, dict) and isinstance(fact.get("provenance"), dict)
        and parse_date(fact["provenance"].get("captured_at"))})
    start, end = offer.get("effective_from"), offer.get("effective_to")
    temporal = price_period(start, end, current_time()["today"])
    temporal["captured_dates"] = captured_dates
    values.update(verification_date=captured_dates, price_validity=temporal)
    # Include only requested fields and their provenance, never execution inputs as facts.
    return {"status": "ok", "name": row["name"], "vehicle_id": row["vehicle_id"],
            "configuration": configuration, "battery_count": count, "price_basis": price_basis,
            "facts": {field: values[field] for field in values if field in fields},
            "temporal": temporal, "source": catalog.source(row)}


def price_period(start, end, today):
    return assess_period(start, end, today)


LABELS = {"price": "Giá tham khảo trong danh mục xe", "range": "Tầm chạy công bố", "battery_capacity": "Tổng dung lượng pin",
          "battery_type": "Loại pin", "charge_time": "Thời gian sạc tiêu chuẩn công bố",
          "max_speed": "Tốc độ tối đa", "colors": "Màu trong danh mục xe"}
UNITS = {"price": " VND", "range": " km", "battery_capacity": " kWh", "charge_time": " giờ", "max_speed": " km/h"}


def render(data):
    if data["status"] == "needs_clarification":
        return data["message"]
    label = data["name"]
    if data.get("battery_count") is not None:
        label += f" — bản {data['battery_count']:g} pin"
    lines = [label + ":"]
    for field, fact in data["facts"].items():
        if field in {"verification_date", "price_validity"}:
            continue
        value = catalog.value(fact)
        title = LABELS[field]
        if field == "price":
            title += " mua kèm pin" if data["price_basis"] == "with_battery" else " chưa gồm pin"
        if value is None or value == []:
            lines.append(f"- {title}: chưa có dữ liệu xác minh cho cấu hình đang tra cứu.")
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if not math.isfinite(value) or value <= 0:
                lines.append(f"- {title}: chưa có dữ liệu xác minh.")
                continue
            text = f"{value:,.0f}" if field == "price" else f"{value:g}"
        elif isinstance(value, list):
            text = ", ".join(str(v) for v in value)
        else:
            text = str(value)
        lines.append(f"- {title}: {text}{UNITS.get(field, '')}.")
    if "price" in data["facts"]:
        lines.append("Giá theo thông tin xe đã xác minh, chưa phải xác nhận giá lăn bánh hoặc ưu đãi tại cửa hàng.")
    if set(data["facts"]) & {"price", "verification_date", "price_validity"}:
        temporal = data["temporal"]
        dates = temporal["captured_dates"]
        lines.append("Ngày thu thập/xác minh ghi trong nguồn: " +
                     (", ".join(display_date(value) for value in dates) + "." if dates else "chưa có dữ liệu xác nhận."))
        start, end = display_date(temporal["effective_from"]), display_date(temporal["effective_to"])
        if start or end:
            lines.append("Thời hạn giá ghi trong nguồn: " +
                         (f"từ {start}" if start else "không ghi ngày bắt đầu") +
                         (f" đến {end}." if end else "; không ghi ngày kết thúc."))
        else:
            lines.append("Nguồn chưa xác nhận thời hạn áp dụng giá.")
        if temporal["status"] == "expired":
            lines.append("Mức giá trong nguồn đã hết thời hạn áp dụng; không dùng làm giá bán hiện tại.")
        elif temporal["status"] == "future":
            lines.append("Mức giá trong nguồn chưa đến ngày áp dụng; không dùng làm giá bán hiện tại.")
        elif temporal["status"] == "invalid":
            lines.append("Thời hạn trong nguồn không hợp lệ; cần xác minh lại trước khi áp dụng.")
        lines.append("Ngày đối chiếu theo giờ Việt Nam: " + display_date(temporal["as_of_date"]) +
                     ". Em chưa có xác nhận giá bán thực tế áp dụng hôm nay tại cửa hàng.")
    if "range" in data["facts"]:
        lines.append("Quãng đường thực tế phụ thuộc điều kiện sử dụng.")
    return "\n".join(lines)


def invalidate_fact_context(memory, models):
    previous = memory.get("fact_context") or {}
    if models and (len(models) != 1 or models[0] != previous.get("model")):
        memory.pop("fact_context", None)
