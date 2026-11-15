"""Complete model-name groups, with one sourced batch and server-rendered facts."""
from pydantic import BaseModel, ConfigDict, Field

from app.tools import catalog
from app.vehicle_names import model_name
from .vehicle_facts import FactField, lookup, render


class GroupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    group: str | None = Field(min_length=1, max_length=200, description="Name prefix such as Evo or Evo Grand; null lists all active models.")
    fields: list[FactField] = Field(min_length=1, max_length=9)


def lookup_group(group=None, fields=None):
    fields = ["price", "range"] if fields is None else fields
    rows = [row for row in catalog.catalog() if row.get("status") == "active"]
    prefix = model_name(group) if group is not None else None
    selected = rows if prefix is None else [row for row in rows
        if prefix and (model_name(row["name"]) == prefix or model_name(row["name"]).startswith(prefix + " "))]
    if not selected:
        _, candidates = catalog.match(group or "")
        return {"status": "needs_clarification", "candidates": candidates,
                "message": "Em chưa xác định được nhóm xe chị muốn xem. " +
                    ("Chị muốn hỏi " + ", ".join(candidates) + " ạ?" if candidates else "Chị gửi lại tên nhóm hoặc một mẫu xe giúp em nhé.")}
    # No model pagination or per-model LLM requests: every selected row is read.
    vehicles = [lookup(row["vehicle_id"], fields) for row in selected]
    if any(vehicle["status"] != "ok" for vehicle in vehicles):
        # A failed/inconsistent batch is not a successful partial inventory.
        raise ValueError("incomplete_vehicle_group_lookup")
    display_group = " ".join(selected[0]["name"].split()[:len(prefix.split())]) if prefix else None
    return {"status": "ok", "group": display_group, "grouping_basis": "model_name_prefix",
            "model_count": len(vehicles), "vehicles": vehicles,
            "source": {"file": "data_v4/structured/vehicles.json", "id": "vehicles"}}


def render_group(data):
    if data["status"] == "needs_clarification":
        return data["message"]
    lines = ["Các mẫu " + ("mang tên “" + data["group"] + "” " if data.get("group") else "") + "hiện có trong danh mục xe:"]
    for vehicle in data["vehicles"]:
        # Reuse the configuration-specific fact renderer, omitting its repeated
        # common footnotes. Missing fields remain explicit for each model.
        text = render(vehicle)
        section = text.split("\n")
        details = section[1:] if set(vehicle["facts"]) & {"verification_date", "price_validity"} else [line for line in section[1:] if line.startswith("- ")]
        lines.extend(["", section[0], *details])
        period = vehicle.get("temporal", {}).get("status")
        if "price" in vehicle["facts"] and period in {"expired", "future", "invalid"}:
            lines.append({"expired": "Giá trong nguồn đã hết thời hạn áp dụng.",
                          "future": "Giá trong nguồn chưa đến ngày áp dụng.",
                          "invalid": "Thời hạn giá trong nguồn cần được xác minh lại."}[period])
    if any("price" in vehicle["facts"] for vehicle in data["vehicles"]):
        lines.extend(["", "Giá là thông tin tham khảo đã xác minh trong danh mục xe, chưa phải xác nhận giá bán áp dụng hôm nay hoặc ưu đãi tại cửa hàng."])
    if any("range" in vehicle["facts"] for vehicle in data["vehicles"]):
        lines.append("Tầm chạy được ghi theo cấu hình pin của từng mẫu; quãng đường thực tế phụ thuộc điều kiện sử dụng.")
    lines.append("Danh sách được nhóm theo tên xe trong hệ thống, không phải phân loại dòng xe chính thức của hãng.")
    return "\n".join(lines)
