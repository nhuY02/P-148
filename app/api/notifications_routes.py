"""Real-time notifications routes, WebSocket connection manager, and REST endpoints."""

import asyncio
import logging
import json
import os
import jwt
from collections import defaultdict
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_user
from app.persistence import NotificationRow, SessionLocal, UserRow
from app.services.auth import decode_token, validate_account_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notifications", tags=["notifications"])
WS_AUTH_TIMEOUT_SECONDS = 5


class NotificationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    lead_id: str | None = None
    title: str
    message: str
    kind: str
    link: str | None = None
    is_read: bool
    created_at: str


class NotificationListResponse(BaseModel):
    items: list[NotificationItem]
    total: int
    unread_count: int


def notif_to_dict(row: NotificationRow) -> dict:
    created_str = (
        row.created_at.isoformat()
        if isinstance(row.created_at, datetime)
        else str(row.created_at)
    )
    return {
        "id": row.id,
        "user_id": row.user_id,
        "lead_id": row.lead_id,
        "title": row.title,
        "message": row.message,
        "kind": row.kind,
        "link": row.link,
        "is_read": row.is_read,
        "created_at": created_str,
    }


class NotificationManager:
    """In-memory manager tracking active WebSocket connections per user_id."""

    def __init__(self):
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, user_id: str, websocket: WebSocket):
        async with self._lock:
            self._connections[user_id].add(websocket)
        logger.info("User %s connected to notifications WebSocket (total: %d)", user_id, len(self._connections[user_id]))

    async def disconnect(self, user_id: str, websocket: WebSocket):
        async with self._lock:
            if user_id in self._connections:
                self._connections[user_id].discard(websocket)
                if not self._connections[user_id]:
                    del self._connections[user_id]
        logger.info("User %s disconnected from notifications WebSocket", user_id)

    async def send_to_user(self, user_id: str, payload: dict):
        targets = list(self._connections.get(user_id, []))
        if not targets:
            return
        dead = []
        for ws in targets:
            try:
                with SessionLocal() as db:
                    validate_account_token(decode_token(ws.state.auth_token), ws.state.auth_token, db)
                await ws.send_json(payload)
            except (ValueError, jwt.PyJWTError):
                await ws.close(code=status.WS_1008_POLICY_VIOLATION)
                dead.append(ws)
            except Exception as exc:
                logger.warning("Failed to push notification to ws for user %s: %s", user_id, exc)
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections[user_id].discard(ws)
                if user_id in self._connections and not self._connections[user_id]:
                    del self._connections[user_id]


manager = NotificationManager()

MAIN_LOOP: asyncio.AbstractEventLoop | None = None


def broadcast_notification_to_user(user_id: str, payload: dict):
    """Safely dispatch notification send to the running asyncio loop."""
    global MAIN_LOOP
    coro = manager.send_to_user(user_id, payload)
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(coro)
    except RuntimeError:
        if MAIN_LOOP and MAIN_LOOP.is_running():
            asyncio.run_coroutine_threadsafe(coro, MAIN_LOOP)
        else:
            try:
                import anyio.from_thread
                anyio.from_thread.run(manager.send_to_user, user_id, payload)
            except Exception as e:
                logger.error("Could not broadcast notification to %s: %s", user_id, e)


@router.get("", response_model=NotificationListResponse)
def get_user_notifications(
    current_user: Annotated[UserRow, Depends(require_user)],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    """Retrieve notifications for the current authenticated user."""
    rows = (
        db.query(NotificationRow)
        .filter(NotificationRow.user_id == current_user.id)
        .order_by(NotificationRow.created_at.desc())
        .limit(limit)
        .all()
    )
    unread_count = (
        db.query(NotificationRow)
        .filter(NotificationRow.user_id == current_user.id, NotificationRow.is_read.is_(False))
        .count()
    )
    total = (
        db.query(NotificationRow)
        .filter(NotificationRow.user_id == current_user.id)
        .count()
    )
    return {
        "items": [notif_to_dict(r) for r in rows],
        "total": total,
        "unread_count": unread_count,
    }


@router.patch("/{notification_id}/read", response_model=dict)
def mark_notification_as_read(
    notification_id: str,
    current_user: Annotated[UserRow, Depends(require_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Mark a specific notification as read."""
    notif = db.get(NotificationRow, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy thông báo.",
        )
    if not notif.is_read:
        notif.is_read = True
        db.commit()

    unread_count = (
        db.query(NotificationRow)
        .filter(NotificationRow.user_id == current_user.id, NotificationRow.is_read.is_(False))
        .count()
    )
    return {"status": "ok", "unread_count": unread_count}


@router.patch("/read-all", response_model=dict)
def mark_all_notifications_as_read(
    current_user: Annotated[UserRow, Depends(require_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """Mark all notifications of the current user as read."""
    db.query(NotificationRow).filter(
        NotificationRow.user_id == current_user.id,
        NotificationRow.is_read.is_(False),
    ).update({"is_read": True})
    db.commit()
    return {"status": "ok", "unread_count": 0}


@router.websocket("/ws")
async def websocket_notifications_endpoint(websocket: WebSocket):
    """Authenticate in the first frame; credentials never belong in the URL."""
    origin = websocket.headers.get("origin")
    allowed_origins = {value.strip() for value in os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",") if value.strip()}
    # Browsers send Origin; non-browser clients must still prove token ownership.
    if websocket.query_params or (origin is not None and origin not in allowed_origins):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    try:
        frame = await asyncio.wait_for(websocket.receive_text(), timeout=WS_AUTH_TIMEOUT_SECONDS)
        if len(frame) > 8192:
            raise ValueError("Invalid authentication frame")
        auth = json.loads(frame)
        if not isinstance(auth, dict) or set(auth) != {"type", "token"} or auth["type"] != "authenticate":
            raise ValueError("Invalid authentication frame")
        token = auth["token"]
        if not isinstance(token, str) or not token or len(token) > 4096:
            raise ValueError("Invalid authentication token")
        payload = decode_token(token)
        sub = payload.get("sub")
        if not sub:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except WebSocketDisconnect:
        return
    except (ValueError, jwt.PyJWTError, asyncio.TimeoutError, KeyError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Look up real user id in database
    user_id = str(sub)
    unread_count = 0
    with SessionLocal() as db:
        try:
            user = validate_account_token(payload, token, db)
        except ValueError:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        user_id = user.id
        unread_count = (
            db.query(NotificationRow)
            .filter(NotificationRow.user_id == user_id, NotificationRow.is_read.is_(False))
            .count()
        )

    websocket.state.auth_token = token
    await manager.connect(user_id, websocket)
    try:
        # Send initial connected event with current unread count
        await websocket.send_json({
            "type": "connected",
            "user_id": user_id,
            "unread_count": unread_count,
        })
        while True:
            # Heartbeat ping/pong or client action
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=15)
            except asyncio.TimeoutError:
                data = None
            with SessionLocal() as db:
                validate_account_token(decode_token(token), token, db)
            if data == "ping":
                await websocket.send_text("pong")
    except (ValueError, jwt.PyJWTError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        await manager.disconnect(user_id, websocket)
    except WebSocketDisconnect:
        await manager.disconnect(user_id, websocket)
    except Exception as exc:
        logger.debug("WebSocket error for user %s: %s", user_id, exc)
        await manager.disconnect(user_id, websocket)
