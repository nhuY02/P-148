"""Remember successful read tasks, never customer text, prices, or write actions."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .vehicle_facts import FactField

KEY = "read_topic"


class ReadTopic(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: Literal["list_vehicle_models", "get_vehicle_facts"]
    subject: str | None = Field(default=None, max_length=200)
    fields: list[FactField] = Field(min_length=1, max_length=9)
    configuration: str | None = Field(default=None, max_length=100)
    price_basis: Literal["with_battery", "without_battery"] = "with_battery"
    clarification_turns: int = Field(default=0, ge=0, le=1)


def read_topic(memory):
    try:
        return ReadTopic.model_validate(memory.get(KEY)).model_dump()
    except (ValidationError, TypeError):
        return None


def remember_read(memory, data, *, group=False, requested_fields=None):
    fields = requested_fields or (data["vehicles"][0]["facts"] if group else data["facts"])
    memory[KEY] = ReadTopic(
        task="list_vehicle_models" if group else "get_vehicle_facts",
        subject=data.get("group") if group else data["name"],
        fields=list(fields), configuration=None if group else data.get("configuration"),
        price_basis="with_battery" if group else data["price_basis"],
    ).model_dump()


def finish_read_context(metrics, state):
    """Changing tasks or a failed read must not reactivate a stale read topic."""
    memory = state["native_memory"]
    reason = metrics.get("stop_reason")
    if metrics.get("verifier_pass") and reason in {"vehicle_group", "vehicle_facts", "faq_hit"}:
        return
    topic = read_topic(memory)
    if reason == "scope_unclear" and topic and topic["clarification_turns"] == 0:
        topic["clarification_turns"] = 1
        memory[KEY] = topic
    else:
        memory.pop(KEY, None)


def clarification_for(memory, default):
    topic = read_topic(memory)
    if not topic:
        return default
    if topic["task"] == "list_vehicle_models":
        return "Chị muốn tiếp tục xem các mẫu trong một nhóm xe như vừa rồi, hay hỏi giá/thông số của một mẫu cụ thể ạ?"
    labels = {"price": "giá", "range": "tầm chạy", "battery_capacity": "dung lượng pin",
              "battery_type": "loại pin", "charge_time": "thời gian sạc", "max_speed": "tốc độ tối đa",
              "colors": "màu xe", "verification_date": "ngày xác minh thông tin", "price_validity": "thời hạn giá"}
    focus = ", ".join(labels[field] for field in topic["fields"])
    return f"Chị muốn hỏi tiếp về {focus} của mẫu xe nào, hay chuyển sang nội dung khác ạ?"
