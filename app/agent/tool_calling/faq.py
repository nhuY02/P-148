"""Curated exact-alias FAQ. Misses leave tool selection to the native model."""
import hashlib
import json
import logging
import math
import threading
import time
import unicodedata
from pathlib import Path

from app.tools import catalog

from .compatibility import presentation
from .evidence import TurnEvidence
from .tool_executor import ToolExecutor
from .vehicle_facts import invalidate_fact_context
from .vehicle_facts import render as render_vehicle_facts
from .conversation_context import KEY as READ_TOPIC_KEY, ReadTopic, remember_read

BANK = Path(__file__).with_name("faq_bank.json")
logger = logging.getLogger(__name__)
_LOCK = threading.Lock()
_SOURCE_VERSION = None


def normalize(text):
    # Only spelling format changes. Never strip negation, units or numbers.
    return " ".join(unicodedata.normalize("NFC", text).casefold().split()).rstrip("?!.").strip()


def source_version():
    global _SOURCE_VERSION
    files = [catalog.ROOT / "data_v4/structured/vehicles.json",
             catalog.ROOT / "data_v4/sources/source_registry.json"]
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path).encode())
        digest.update(path.read_bytes() if path.exists() else b"missing")
    version = digest.hexdigest()
    with _LOCK:
        if version != _SOURCE_VERSION:
            catalog.catalog.cache_clear()
            catalog._source_registry.cache_clear()
            _SOURCE_VERSION = version
    return version


def match(message, old, bank):
    if old.pending_clarification or old.native_memory.get("pending_action"):
        return None
    query = normalize(message)
    matches = []
    for entry in bank["entries"]:
        if entry.get("status") != "active":
            continue
        if entry["kind"] != "static" and old.history and not old.native_memory.get("faq_context_safe"):
            continue
        models = catalog.catalog() if entry["kind"] == "vehicle" else [None]
        for model in models:
            if model is not None and model.get("status") != "active":
                continue
            for alias in entry["aliases"]:
                phrase = alias.format(model=model["name"]) if model else alias
                if query in {normalize(phrase), normalize(catalog.plain(phrase))}:
                    matches.append((entry, model["name"] if model else None))
                    break
    # Conflicting definitions or entity names always abstain.
    distinct = {(entry["id"], model) for entry, model in matches}
    return matches[0] if len(distinct) == 1 else None


def render(entry, data):
    field = entry["field"]
    if field == "cheapest":
        vehicles = data.get("vehicles", [])
        if len(vehicles) != 5 or any(not numeric(v.get("price_vnd")) for v in vehicles):
            return None
        return "Các mẫu có giá tham khảo trong danh mục xe thấp nhất (mua kèm pin):\n\n" + "\n".join(
            f"- {v['name']}: {v['price_vnd']:,.0f} VND." for v in vehicles)
    vehicle = data.get("vehicle", {})
    name = vehicle.get("name")
    if not name:
        return None
    if field == "price":
        price = vehicle.get("price_vnd")
        if not numeric(price):
            return None
        return f"{name}: giá tham khảo trong danh mục xe mua kèm pin {price:,.0f} VND. Đây không phải xác nhận giá lăn bánh hoặc giá riêng tại địa phương."
    if field == "colors":
        colors = vehicle.get("colors")
        if not isinstance(colors, list) or not colors or not all(isinstance(c, str) for c in colors):
            return None
        return f"{name} có các màu trong danh mục xe: {', '.join(colors)}. Vui lòng xác nhận màu thực tế với cửa hàng."
    if field in {"range", "range_one_battery"}:
        distance = vehicle.get("range_km")
        if not numeric(distance):
            return None
        configuration = "phiên bản xe được ghi nhận" if field == "range" else "cấu hình một pin"
        return f"{name}: tầm chạy công bố {distance:g} km theo {configuration}. Quãng đường thực tế phụ thuộc điều kiện sử dụng."
    if field == "speed" and numeric(vehicle.get("max_speed_kmh")):
        return f"{name}: tốc độ tối đa theo thông tin xe đã xác minh {vehicle['max_speed_kmh']:g} km/h."
    if field in {"license", "registration"}:
        key = "license_requirement" if field == "license" else "registration_requirement"
        value = vehicle.get(key)
        if value not in {"required", "not_required"}:
            return None
        action = "giấy phép lái xe" if field == "license" else "đăng ký xe"
        return f"Theo thông tin xe đã xác minh, {name} {'yêu cầu' if value == 'required' else 'không yêu cầu'} {action}. Thông tin này không xác nhận điều kiện tuổi hoặc hồ sơ của người sử dụng."
    if field == "url" and isinstance(vehicle.get("url"), str) and vehicle["url"].startswith("https://"):
        return f"Trang sản phẩm chính thức của {name}: {vehicle['url']}"
    if field == "summary":
        facts = [("giá tham khảo trong danh mục xe mua kèm pin", vehicle.get("price_vnd"), "VND"),
                 ("tầm chạy công bố", vehicle.get("range_km"), "km"),
                 ("tốc độ tối đa", vehicle.get("max_speed_kmh"), "km/h")]
        if all(numeric(value) for _, value, _ in facts):
            colors = vehicle.get("colors")
            if not isinstance(colors, list) or not colors or not all(isinstance(color, str) for color in colors):
                return None
            return (name + ":\n" + "\n".join(f"- {label}: {value:,.0f} {unit}." for label, value, unit in facts)
                    + "\n- Màu trong danh mục xe: " + ", ".join(colors) + ".")
    return None


def numeric(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def price_is_with_battery(name):
    row, _ = catalog.match(name)
    return row is not None and any(
        offer.get("price_type") == "purchase_with_battery"
        and catalog.value(offer.get("amount_vnd")) == catalog.price(row)
        for offer in row.get("pricing", {}).get("offers", []))


async def try_answer(old, message, registry, cfg, progress_callback=None):
    if not cfg.native_faq_enabled:
        return None
    started = time.perf_counter()
    try:
        bank_bytes = BANK.read_bytes()
        bank = json.loads(bank_bytes)
        if bank.get("version") != 1:
            return None
        version = source_version()
        selected = match(message, old, bank)
        if selected is None:
            return None
        entry, model = selected
        executor = ToolExecutor(registry, cfg, old, message)
        intent = "unclear"
        if entry["kind"] == "static":
            reply = entry["answer"]
            data = {"source": {"file": "app/agent/tool_calling/faq_bank.json", "id": entry["id"]}}
            invocations = [{"result": {"status": "success", "data": data}}]
        else:
            fact_price = entry["field"] == "price"
            tool_name = "get_vehicle_facts" if fact_price else entry["tool"]
            spec = registry.get(tool_name)
            if spec is None or spec.writes:
                return None
            if entry["field"] in {"price", "summary"} and not price_is_with_battery(model):
                return None
            if entry["field"] == "range_one_battery":
                row, _ = catalog.match(model)
                if not row or not any(r.get("config_id") == "one_battery" and catalog.value(r.get("battery_count")) == 1
                                      for r in row.get("ranges", [])):
                    return None
            call = {"id": "faq-" + entry["id"], "function": {
                "name": tool_name, "arguments": json.dumps(
                    {"model": model, **({"fields": ["price"]} if fact_price else {}),
                     **({"show_vehicle_cards": True} if entry["field"] == "summary" else {})} if model else {})}}
            result = await executor.execute(call, remaining=cfg.agent_tool_timeout)
            if result["status"] not in {"ok", "success"}:
                return None
            data = result["data"]
            if entry["field"] == "cheapest" and any(not price_is_with_battery(v["name"]) for v in data.get("vehicles", [])):
                return None
            reply = render_vehicle_facts(data) if fact_price else render(entry, data)
            invocations, intent = executor.invocations, spec.intent
        if not reply or not TurnEvidence.collect(old, message, invocations).check(reply)[0]:
            return None
        models, cards, sources = presentation(invocations, answer_text=reply)
        new = old.model_copy(deep=True)
        new.runtime, new.state_version = "native", 2
        new.history = (old.history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}])[-cfg.max_history_turns * 2:]
        new.last_models = models or old.last_models
        invalidate_fact_context(new.native_memory, models)
        new.native_memory.pop(READ_TOPIC_KEY, None)
        if entry.get("field") == "price" and entry["kind"] == "vehicle":
            remember_read(new.native_memory, data)
        elif entry["kind"] == "vehicle":
            fields = {"colors": ["colors"], "range": ["range"], "range_one_battery": ["range"],
                      "speed": ["max_speed"], "summary": ["price", "range", "max_speed", "colors"]}.get(entry["field"])
            if fields:
                new.native_memory[READ_TOPIC_KEY] = ReadTopic(task="get_vehicle_facts", subject=model, fields=fields,
                    configuration="one_battery" if entry["field"] == "range_one_battery" else None).model_dump()
        new.native_memory.update({"last_stop_reason": "faq_hit", "last_faq_id": entry["id"],
                                  "faq_context_safe": not old.history or old.native_memory.get("faq_context_safe", False)})
        if callable(progress_callback):
            progress_callback({"type": "progress", "stage": "faq", "status": "complete", "label": "Đã tìm thấy FAQ phù hợp và kiểm tra nguồn."})
        logger.info("native_faq_hit faq_id=%s bank_version=%s model_calls=0", entry["id"], bank["version"])
        return {
            "reply": reply, "intent": intent, "source": "faq", "path": "faq", "mask": 0,
            "needs_handoff": bool(new.pending_handoff), "ticket_id": new.pending_handoff,
            "used_tools": [i["tool_name"] for i in executor.invocations], "sources": sources, "recommendations": cards,
            "cost_usd": 0, "input_tokens": 0, "output_tokens": 0, "model": "faq/template",
            "llm_calls": [], "model_calls": 0, "model_call_count": 0, "model_calls_total": new.total_model_calls,
            "tool_steps": len(executor.invocations), "retry_count": 0, "clarify": False,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2), "verifier_pass": True,
            "stop_reason": "faq_hit", "faq_id": entry["id"], "faq_version": bank["version"],
            "faq_source_fingerprint": version, "faq_bank_fingerprint": hashlib.sha256(bank_bytes).hexdigest(),
        }, new.model_dump()
    except Exception as exc:
        logger.warning("native_faq_miss error_type=%s", type(exc).__name__)
        return None
