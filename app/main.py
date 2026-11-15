import asyncio
import hmac
import json
import logging
import os
import re
import threading
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal
from pathlib import Path
from uuid import uuid4

import jwt
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.input_validation import LIMITS

from app.config import get_settings
from app.answer_format import format_response
from app.graph import QUEUE, process
from app.nlu.schema import ChatRequest
from app.persistence import (
    ConversationRow,
    HandoffRow,
    MessageRow,
    SessionLocal,
    UserRow,
    get_session,
    init_db,
    redact,
    save_turn,
)
from app.api import auth_routes, leads_routes, notifications_routes, admin_routes
from app.api import trial_routes
from app.services.seed import seed_configured_accounts
from app.services.auth import IdleSessionExpired, PasswordChangeRequired, validate_account_token
from app.telemetry import request_id_context
from app.security import SecurityMiddleware, security_headers
from app.agent.tool_calling.quota import QuotaController, SqlQuotaStore, client_network, quota_context
from app.agent.tool_calling.finance import FinanceActor, finance_actor, finance_ui_action


@asynccontextmanager
async def lifespan(_app: FastAPI):
    notifications_routes.MAIN_LOOP = asyncio.get_running_loop()
    init_db()
    seed_configured_accounts()
    try:
        yield
    finally:
        from app.observability import shutdown
        await asyncio.to_thread(shutdown)


app = FastAPI(title="VF020-17 Intent Pipeline", version="1.0.0", lifespan=lifespan)
app.include_router(auth_routes.router, prefix="/api/v1")
app.include_router(leads_routes.router, prefix="/api/v1")
app.include_router(notifications_routes.router, prefix="/api/v1")
app.include_router(admin_routes.router, prefix="/api/v1")
app.include_router(trial_routes.router, prefix="/api/v1")
logger = logging.getLogger(__name__)


@app.exception_handler(RequestValidationError)
async def safe_password_validation(request: Request, exc: RequestValidationError):
    # FastAPI's default validation response echoes invalid input, including secrets.
    if request.url.path == "/api/v1/auth/password":
        return JSONResponse(status_code=422, content={"detail": "Thông tin đổi mật khẩu không hợp lệ. Vui lòng kiểm tra các trường đã nhập."})
    if request.url.path in {"/api/v1/tools/cost/estimate", "/api/v1/tools/installment/estimate",
                            "/api/v1/leads", "/api/v1/recommendations", "/api/v1/vehicles/compare"}:
        # Invalid JSON numbers such as 1e1000 decode to infinity. Do not echo
        # those values into JSONResponse, where they would turn a 422 into 500.
        return JSONResponse(status_code=422, content={"detail": [
            {key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()
        ]})
    return await request_validation_exception_handler(request, exc)


logger.setLevel(logging.INFO)
_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, tuple[float, int]] = {}
DATA_ROOT = Path(__file__).resolve().parents[1] / "data_v4" / "structured" / "vehicles.json"
_CORS_ORIGINS_RAW = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
_ALLOWED_ORIGINS = [origin.strip() for origin in _CORS_ORIGINS_RAW.split(",") if origin.strip()]
_ALLOW_CREDENTIALS = "*" not in _ALLOWED_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=_ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Session-Reason", "Retry-After", "X-Auth-Error"],
)


class FrontendChatBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=5000)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=100)
    session_token: str | None = Field(default=None, max_length=500)
    action_id: Literal["finance-assisted", "finance-retry"] | None = None

    @field_validator("message")
    @classmethod
    def reject_blank_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value

    @field_validator("conversation_id")
    @classmethod
    def reject_blank_conversation_id(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("conversation_id must not be blank")
        return value


@app.exception_handler(Exception)
async def sanitized_unexpected_error(_request: Request, exc: Exception):
    logger.error("api_unhandled_error error_type=%s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Dịch vụ tạm thời không khả dụng. Vui lòng thử lại."}, headers=security_headers())


def _session_owner(session_id: str) -> str | None:
    with SessionLocal() as db:
        row = db.get(ConversationRow, session_id)
        return row.owner_id if row else None


def _authenticate(authorization: str | None) -> str:
    settings = get_settings()
    if not settings.jwt_secret_key or not authorization:
        raise HTTPException(401, "Phiên trò chuyện không còn hợp lệ. Chị tải lại trang để tiếp tục nhé.", headers={"WWW-Authenticate": "Bearer"})
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(401, "Phiên trò chuyện không còn hợp lệ. Chị tải lại trang để tiếp tục nhé.", headers={"WWW-Authenticate": "Bearer"})
    token = parts[1]
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"], options={"require": ["sub", "exp"]})
    except jwt.PyJWTError:
        raise HTTPException(401, "Phiên truy cập đã hết hạn hoặc không còn hợp lệ. Chị tải lại trang hoặc đăng nhập lại nhé.", headers={"WWW-Authenticate": "Bearer"}) from None
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.strip() or len(subject) > 100:
        raise HTTPException(401, "Phiên truy cập không còn hợp lệ. Chị tải lại trang hoặc đăng nhập lại nhé.", headers={"WWW-Authenticate": "Bearer"})
    if payload.get("typ") == "guest":
        if not re.fullmatch(r"guest-[0-9a-f]{32}", subject):
            raise HTTPException(401, "Phiên khách không hợp lệ.")
    else:
        try:
            with SessionLocal() as db:
                subject = validate_account_token(payload, token, db).id
        except PasswordChangeRequired as exc:
            raise HTTPException(403, str(exc), headers={"X-Session-Reason": "password_change_required"}) from None
        except IdleSessionExpired as exc:
            raise HTTPException(401, str(exc), headers={"WWW-Authenticate": "Bearer", "X-Session-Reason": "idle"}) from None
        except ValueError:
            raise HTTPException(401, "Phiên đã kết thúc hoặc quyền tài khoản đã thay đổi.",
                                headers={"WWW-Authenticate": "Bearer"}) from None
    return subject


def _create_guest_session() -> tuple[str, str]:
    settings = get_settings()
    if not settings.jwt_secret_key:
        raise HTTPException(503, "Chưa cấu hình khóa ký phiên tư vấn.")
    owner_id = f"guest-{uuid4().hex}"
    token = jwt.encode(
        {"sub": owner_id, "exp": datetime.now(UTC) + timedelta(hours=12), "typ": "guest"},
        settings.jwt_secret_key,
        algorithm="HS256",
    )
    return owner_id, token


def _require_session_owner(session_id: str, owner_id: str, guest_token: str | None = None) -> None:
    try:
        stored_owner = _session_owner(session_id)
    except Exception as exc:
        logger.error("session_lookup_failed error_type=%s", type(exc).__name__)
        raise HTTPException(503, "Không thể kiểm tra phiên lúc này.") from None
    if stored_owner is not None and stored_owner != owner_id:
        # After login, retain a guest's finance draft only when the caller
        # proves possession of BOTH the account token and that guest token.
        claimed = False
        if guest_token and stored_owner.startswith("guest-"):
            try:
                payload = jwt.decode(guest_token, get_settings().jwt_secret_key, algorithms=["HS256"],
                                     options={"require": ["sub", "exp"]})
            except jwt.PyJWTError:
                payload = {}
            if payload.get("typ") == "guest" and payload.get("sub") == stored_owner:
                from sqlalchemy import update
                with SessionLocal.begin() as db:
                    user = db.get(UserRow, owner_id)
                    if user and user.is_active and user.role == "customer":
                        claimed = bool(db.execute(update(ConversationRow).where(
                            ConversationRow.id == session_id, ConversationRow.owner_id == stored_owner
                        ).values(owner_id=owner_id)).rowcount)
        if not claimed:
            raise HTTPException(403, "Không có quyền truy cập phiên này.")
    if stored_owner is None:
        with SessionLocal() as db:
            exists = db.get(ConversationRow, session_id) is not None
        if exists:
            # Historical ownerless sessions cannot be claimed by the first caller.
            raise HTTPException(403, "Phiên cũ chưa được gắn chủ sở hữu.")


@app.middleware("http")
async def configured_rate_limit(request: Request, call_next):
    if request.url.path not in ("/chat", "/api/v1/chat", "/api/v1/chat/stream"):
        return await call_next(request)
    settings = get_settings()
    now = time.monotonic()
    client_key = request.client.host if request.client else "unknown"
    with _RATE_LOCK:
        started, count = _RATE_BUCKETS.get(client_key, (now, 0))
        if now - started >= settings.rate_limit_window_seconds:
            started, count = now, 0
        if count >= settings.rate_limit_requests:
            return JSONResponse(status_code=429, content={"detail": "Vượt giới hạn yêu cầu. Vui lòng thử lại sau."})
        _RATE_BUCKETS[client_key] = (started, count + 1)
        if len(_RATE_BUCKETS) > 10_000:
            _RATE_BUCKETS.update(
                {key: value for key, value in list(_RATE_BUCKETS.items()) if now - value[0] < settings.rate_limit_window_seconds}
            )
    return await call_next(request)


@app.middleware("http")
async def request_telemetry(request: Request, call_next):
    request_id = uuid4().hex
    request_token = request_id_context.set(request_id)
    network_token = client_network.set(request.client.host if request.client else "unknown")
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        route = request.scope.get("route")
        route_name = getattr(route, "path", "unmatched")
        logger.error(
            "http_request request_id=%s route=%s status=500 duration_ms=%.2f error_type=%s",
            request_id, route_name, (time.perf_counter() - started) * 1000, type(exc).__name__,
        )
        raise
    finally:
        request_id_context.reset(request_token)
        client_network.reset(network_token)
    route = request.scope.get("route")
    route_name = getattr(route, "path", "unmatched")
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "http_request request_id=%s route=%s status=%s duration_ms=%.2f",
        request_id, route_name, response.status_code, (time.perf_counter() - started) * 1000,
    )
    return response


app.add_middleware(SecurityMiddleware)


def _catalog_value(item):
    return item.get("value") if isinstance(item, dict) and "value" in item else item


@lru_cache(maxsize=1)
def _catalog_rows():
    with DATA_ROOT.open(encoding="utf-8") as data_file:
        return json.load(data_file)["vehicles"]


def _catalog_source(row):
    offer = next(
        (item for item in row.get("pricing", {}).get("offers", []) if item.get("price_type") == "purchase_with_battery"),
        None,
    )
    amount = offer.get("amount_vnd") if offer else None
    provenance = amount.get("provenance", {}) if isinstance(amount, dict) else {}
    return {
        "data_source": "data_v4/structured/vehicles.json",
        "technical_source": provenance.get("source_title") or "data_v4/structured/vehicles.json",
        "technical_source_url": provenance.get("source_url"),
        "verified_at": provenance.get("captured_at") or "",
    }


def _frontend_vehicle(row):
    offers = row.get("pricing", {}).get("offers", [])
    with_battery = next((o for o in offers if o.get("price_type") == "purchase_with_battery"), None)
    without_battery = next((o for o in offers if o.get("price_type") == "purchase_without_battery"), None)
    ranges = row.get("ranges", [])
    if isinstance(ranges, dict):
        ranges = [ranges]
    standard_range = next((x for x in ranges if x.get("config_id") == "one_battery"), ranges[0] if ranges else {})
    battery = row.get("battery_system", {})
    chemistry = _catalog_value(battery.get("chemistry"))
    configs = row.get("configurations", [])
    config = configs[0] if isinstance(configs, list) and configs else configs if isinstance(configs, dict) else {}
    capacity = None
    battery_count = battery.get("commercial_default_count")
    if config:
        capacity = _catalog_value(config.get("total_energy_kwh"))
    charging = row.get("charging", {})
    price_with = _catalog_value(with_battery.get("amount_vnd")) if with_battery else None
    price_without = _catalog_value(without_battery.get("amount_vnd")) if without_battery else None
    return {
        "identity": {"vehicle_id": row["vehicle_id"], "model": row["name"], "variant": None, "vehicle_type": row.get("segment")},
        "sales": {"price_vnd": price_with or price_without, "price_with_battery_vnd": price_with, "price_includes_battery": bool(with_battery), "sale_status": row.get("status"), "recommendation_eligible": row.get("status") == "active"},
        "performance": {"range_standard_km": _catalog_value(standard_range.get("range_km")), "range_max_km": None, "max_speed_kmh": _catalog_value(row.get("performance", {}).get("max_speed_kmh")), "rated_power_w": _catalog_value(row.get("performance", {}).get("rated_motor_power_w")), "max_power_w": _catalog_value(row.get("performance", {}).get("max_motor_power_w"))},
        "battery": {"type": chemistry, "total_capacity_kwh": capacity, "count": _catalog_value(battery_count), "main_battery_removable": _catalog_value(battery.get("removable")), "battery_swap_supported": _catalog_value(battery.get("battery_swap_supported"))},
        "charging": {"charging_time_standard_hours": _catalog_value(charging.get("standard_charge_hours")), "charger_power_w": _catalog_value(charging.get("charger_power_w"))},
        "utility": {"positioning": row.get("positioning"), "segment": row.get("segment")},
        "features": row.get("features", {}),
        "source": _catalog_source(row),
        "colors": _catalog_value(row.get("colors")) or [],
    }


async def _process_turn(session_id: str, message: str, owner_id: str, progress_callback=None, *, action_id=None):
    if len(message) > get_settings().max_message_chars:
        raise HTTPException(413, "Tin nhắn vượt quá giới hạn độ dài.")
    state = get_session(session_id) or {}
    runtime = state.get("runtime") or ("legacy" if state.get("history") else get_settings().agent_runtime)
    if runtime != "native":
        with SessionLocal() as db:
            turn_count = db.query(MessageRow).filter_by(session_id=session_id, role="user").count()
        if turn_count >= get_settings().max_turns_per_session:
            raise HTTPException(429, "Phiên đã đạt giới hạn lượt trao đổi.")
    logger.info("chat_input request_id=%s text=%r", request_id_context.get(), redact(message))
    # Guests share an IP-scoped quota across new guest tokens in every environment.
    subject = owner_id
    if re.fullmatch(r"guest-[0-9a-f]{32}", owner_id):
        subject = "guest-network:" + hmac.new(get_settings().jwt_secret_key.encode(), client_network.get().encode(), "sha256").hexdigest()
    quota_token = quota_context.set(QuotaController(SqlQuotaStore(SessionLocal), subject))
    finance_token = finance_actor.set(FinanceActor(owner_id, SessionLocal))
    finance_ui_token = finance_ui_action.set(action_id or "")
    try:
        if progress_callback is None:
            metrics, new = await process(session_id, message, state)
        else:
            metrics, new = await process(session_id, message, state, progress_callback=progress_callback)
    finally:
        finance_actor.reset(finance_token)
        finance_ui_action.reset(finance_ui_token)
        quota_context.reset(quota_token)
    metrics, new = format_response(metrics, new)
    ticket = next((row for row in QUEUE.items if row["id"] == metrics.get("ticket_id")), None)
    ticket_data = (
        {"id": ticket["id"], "intent": ticket["intent"], "reason": ticket["reason"], "summary": ticket["summary"]}
        if ticket
        else None
    )
    save_turn(session_id, new, message, metrics["reply"], metrics, ticket_data, owner_id=owner_id)
    logger.info("chat_output request_id=%s text=%r", request_id_context.get(), redact(metrics["reply"]))
    cfg = get_settings()
    metrics["cost_warning"] = (
        None if metrics.get("cost_usd") is None else new["total_cost_usd"] >= cfg.max_cost_per_conversation_usd
    )
    if runtime == "native":
        metrics["cost_warning"] = metrics.get("quota", {}).get("reason") == "global_cost"
    metrics["model_budget_exhausted"] = bool(metrics.get("quota", {}).get("limited")) if runtime == "native" else new.get("total_model_calls", 0) >= cfg.max_model_calls_per_conversation
    return metrics


@app.post("/chat")
async def chat(body: ChatRequest, authorization: str | None = Header(default=None)):
    owner_id = _authenticate(authorization)
    _require_session_owner(body.session_id, owner_id)
    return await _process_turn(body.session_id, body.message, owner_id)


@app.post("/api/v1/chat")
async def frontend_chat(body: FrontendChatBody, authorization: str | None = Header(default=None)):
    session_id = body.conversation_id or str(uuid4())
    guest_token = None
    if authorization:
        owner_id = _authenticate(authorization)
    elif body.conversation_id is None:
        # Public advice can start a guest session. The signed token is
        # returned once and required as Bearer auth for every continuation.
        owner_id, guest_token = _create_guest_session()
    else:
        raise HTTPException(401, "Chưa thể tiếp tục cuộc trò chuyện này. Chị tải lại trang để thử lại nhé.", headers={"WWW-Authenticate": "Bearer"})
    _require_session_owner(session_id, owner_id, body.session_token)
    metrics = await _process_turn(session_id, body.message, owner_id, **({"action_id": body.action_id} if body.action_id else {}))
    return _frontend_chat_payload(session_id, guest_token, metrics)


def _clean_ui_response(text: str) -> str:
    if not text:
        return text
    lines = text.split("\n")
    filtered = []
    for line in lines:
        stripped = line.strip()
        is_bullet = stripped.startswith(("-", "*", "•")) or bool(re.match(r"^\d+\.", stripped))
        if is_bullet:
            lower = stripped.lower()
            if any(marker in lower for marker in ("địa chỉ", "dia chi", "hotline", "điện thoại", "dien thoai", "mở cửa", "mo cua", "phường", "phuong", "quận", "quan", "thành phố", "thanh pho", "showroom", "đại lý", "dai ly")):
                filtered.append(line)
                continue
            if (
                "chi tiết" in lower
                or "vnd" in lower
                or "km" in lower
                or "lựa chọn" in lower
                or "phương án" in lower
                or "phân khúc" in lower
                or "học sinh" in lower
                or "phổ thông" in lower
                or "cao cấp" in lower
            ):
                continue
        filtered.append(line)

    cleaned = "\n".join(filtered)
    cleaned = re.sub(
        r"(vinfast có các lựa chọn theo nhu cầu|ba lựa chọn sau|hai lựa chọn sau|các lựa chọn sau)\s*:",
        "VinFast có các dòng xe phù hợp với nhiều nhu cầu được gợi ý chi tiết bên dưới:",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def _frontend_chat_payload(session_id: str, guest_token: str | None, metrics: dict) -> dict:
    from app.agent.tool_calling.citations import resolve_sources

    sources = metrics.get("citations") or resolve_sources(metrics.get("sources", []))
    return {
        "response": metrics.get("answer_text", metrics["reply"]),
        "conversation_id": session_id,
        "session_token": guest_token,
        "intent": metrics.get("intent"),
        "sources": sources,
        "suggested_actions": metrics.get("suggested_actions", []),
        "recommendations": metrics.get("recommendations", []),
        "needs_handoff": metrics.get("needs_handoff", False),
        "path": metrics.get("path"),
        "mask": metrics.get("mask"),
        "used_tools": metrics.get("used_tools", []),
        "faq_id": metrics.get("faq_id"),
        "runtime": {
            "cost_usd": metrics["cost_usd"], "latency_ms": metrics["latency_ms"],
            "source": metrics.get("source"), "model_calls": metrics.get("model_call_count", 0),
            "input_tokens": metrics.get("input_tokens"), "output_tokens": metrics.get("output_tokens"),
            "verifier_pass": metrics.get("verifier_pass"), "retry_count": metrics.get("retry_count", 0),
            "tool_steps": metrics.get("tool_steps", 0),
            "quota": metrics.get("quota"),
        },
        "scope": None,
        "response_mode": "faq" if metrics.get("path") == "faq" else "pipeline",
    }


@app.post("/api/v1/chat/stream")
async def frontend_chat_stream(body: FrontendChatBody, authorization: str | None = Header(default=None)):
    session_id = body.conversation_id or str(uuid4())
    guest_token = None
    if authorization:
        owner_id = _authenticate(authorization)
    elif body.conversation_id is None:
        owner_id, guest_token = _create_guest_session()
    else:
        raise HTTPException(401, "Chưa thể tiếp tục cuộc trò chuyện này. Chị tải lại trang để thử lại nhé.", headers={"WWW-Authenticate": "Bearer"})
    _require_session_owner(session_id, owner_id, body.session_token)
    if len(body.message) > get_settings().max_message_chars:
        raise HTTPException(413, "Tin nhắn vượt quá giới hạn độ dài.")
    state = get_session(session_id) or {}
    runtime = state.get("runtime") or ("legacy" if state.get("history") else get_settings().agent_runtime)
    if runtime != "native":
        with SessionLocal() as db:
            turn_count = db.query(MessageRow).filter_by(session_id=session_id, role="user").count()
        if turn_count >= get_settings().max_turns_per_session:
            raise HTTPException(429, "Phiên đã đạt giới hạn lượt trao đổi.")

    async def event_stream():
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def publish(event: dict) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, event)

        def run_turn() -> None:
            try:
                metrics = asyncio.run(_process_turn(session_id, body.message, owner_id, publish, action_id=body.action_id))
                publish({"type": "complete", "data": _frontend_chat_payload(session_id, guest_token, metrics)})
            except HTTPException as exc:
                publish({"type": "error", "message": exc.detail, "status": exc.status_code})
            except Exception as exc:
                logger.error("chat_stream_failed error_type=%s", type(exc).__name__)
                publish({"type": "error", "message": "Dịch vụ tạm thời không khả dụng. Vui lòng thử lại."})
            finally:
                publish(None)

        worker = asyncio.create_task(asyncio.to_thread(run_turn))
        while True:
            event = await queue.get()
            if event is None:
                break
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        await worker

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@app.get("/api/v1/vehicles")
def frontend_vehicles():
    return {"items": [_frontend_vehicle(row) for row in _catalog_rows() if row.get("status") == "active"], "count": sum(row.get("status") == "active" for row in _catalog_rows()), "source": "data_v4/structured/vehicles.json"}


@app.get("/api/v1/vehicles/{vehicle_id}")
def frontend_vehicle(vehicle_id: str):
    row = next((row for row in _catalog_rows() if row.get("vehicle_id") == vehicle_id and row.get("status") == "active"), None)
    if row is None:
        raise HTTPException(404, "Không tìm thấy mẫu xe trong danh mục xe.")
    return _frontend_vehicle(row)


@app.get("/sessions/{session_id}")
def session(session_id: str, authorization: str | None = Header(default=None)):
    owner_id = _authenticate(authorization)
    _require_session_owner(session_id, owner_id)
    state = get_session(session_id)
    if state is None:
        raise HTTPException(404, "Không tìm thấy phiên.")
    return state


def staff_guard(x_staff_key: str | None):
    key = get_settings().staff_api_key
    if not key or not x_staff_key or not hmac.compare_digest(x_staff_key, key):
        raise HTTPException(403, "Yêu cầu vai trò nhân viên.")


@app.get("/staff/handoffs")
def handoffs(x_staff_key: str | None = Header(default=None)):
    staff_guard(x_staff_key)
    with SessionLocal() as db:
        rows = db.query(HandoffRow).order_by(HandoffRow.created_at.asc()).all()
        return {
            "items": [
                {
                    "id": x.id,
                    "session_id": x.session_id,
                    "intent": x.intent,
                    "reason": x.reason,
                    "summary": x.summary,
                    "status": x.status,
                }
                for x in rows
            ]
        }


@app.post("/staff/handoffs/{ticket_id}/resolve")
def resolve(ticket_id: str, x_staff_key: str | None = Header(default=None)):
    staff_guard(x_staff_key)
    with SessionLocal.begin() as db:
        row = db.get(HandoffRow, ticket_id)
        if row is None:
            raise HTTPException(404, "Không tìm thấy phiếu.")
        if row.status != "pending":
            raise HTTPException(409, "Chỉ xử lý được phiếu đang chờ.")
        row.status = "resolved"
        row.resolved_at = datetime.now(UTC)
        for queued in QUEUE.items:
            if queued["id"] == ticket_id and queued["status"] == "pending":
                queued["status"] = "resolved"
                queued["resolved_at"] = row.resolved_at.isoformat()
    return {"id": ticket_id, "status": "resolved"}


# Include calculators router (/tools/cost/profiles, /tools/cost/estimate, /tools/installment/estimate, /tools/stores/nearby)
from app.api.calculators_routes import router as calculators_router

app.include_router(calculators_router, prefix="/api/v1")


class VehicleCompareBody(BaseModel):
    vehicle_ids: list[str] = Field(min_length=LIMITS["compare_min"], max_length=LIMITS["compare_max"])

    @field_validator("vehicle_ids")
    @classmethod
    def unique_vehicle_ids(cls, values):
        if any(not item.strip() or len(item) > 100 for item in values) or len(values) != len(set(values)):
            raise ValueError("Vui lòng chọn các mã xe hợp lệ, không trùng nhau.")
        return values


@app.post("/api/v1/vehicles/compare")
def frontend_vehicles_compare(body: VehicleCompareBody):
    items = []
    for vid in body.vehicle_ids:
        row = next((row for row in _catalog_rows() if row.get("vehicle_id") == vid and row.get("status") == "active"), None)
        if row:
            items.append(_frontend_vehicle(row))
    return {"items": items, "count": len(items)}


@app.get("/api/v1/stores")
def frontend_stores():
    stores_path = Path(__file__).resolve().parents[1] / "data_v4" / "operational" / "dealer_locations.json"
    if stores_path.exists():
        with stores_path.open(encoding="utf-8") as f:
            data = json.load(f)
        return {
            "items": [loc for loc in data.get("locations", []) if loc.get("active") is True],
            "count": len(data.get("locations", [])),
            "verified_at": data.get("verified_at", "2026-09-27"),
            "source_url": data.get("source_url", "https://vinfastauto.com"),
        }
    return {"items": [], "count": 0, "verified_at": "2026-09-27", "source_url": ""}


@app.get("/api/v1/services")
def frontend_services():
    return frontend_stores()


@app.get("/api/v1/campaigns")
def frontend_campaigns():
    return {"items": [], "count": 0, "verified_at": "2026-09-27", "as_of": datetime.now(UTC).date().isoformat()}


@app.get("/api/v1/external-lookups")
def frontend_external_lookups():
    return {
        "google_maps": {
            "base_search_url": "https://www.google.com/maps/search/?api=1&query=",
            "queries": {
                "charging_stations": "tram sac xe may dien VinFast",
                "battery_swap": "tram doi pin xe may dien VinFast",
                "dealers": "showroom xe may dien VinFast",
            },
        }
    }


class RecommendationBody(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, strict=True)
    daily_km: float = Field(default=30, gt=0, le=LIMITS["daily_km_max"])
    budget_vnd: float = Field(default=30000000, gt=0, le=LIMITS["vehicle_price_max"])
    purpose: str | None = Field(default=None, max_length=500)
    charging_access: bool | None = None


@app.post("/api/v1/recommendations")
def frontend_recommendations(body: RecommendationBody):
    active = [row for row in _catalog_rows() if row.get("status") == "active"]
    recommended = []
    for row in active:
        price = row.get("price_vnd") or (row.get("sales") or {}).get("price_vnd") or 0
        if price <= body.budget_vnd * 1.25:
            recommended.append({
                "vehicle_id": row.get("vehicle_id"),
                "reasons": [
                    f"Phù hợp ngân sách dự kiến ({round(price):,} đ)",
                    f"Đáp ứng tốt nhu cầu di chuyển {body.daily_km} km/ngày",
                ],
            })
        if len(recommended) >= 3:
            break
    if not recommended and active:
        recommended = [{"vehicle_id": active[0].get("vehicle_id"), "reasons": ["Mẫu xe tiêu biểu được ưa chuộng"]}]
    return {"recommendations": recommended, "recommendation_status": "matched"}




@app.get("/health")
def health():
    return {"status": "ok"}

