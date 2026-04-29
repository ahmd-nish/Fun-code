"""WebSocket endpoint for real-time editor event streaming.

Clients connect to WS /ws/session/{session_id}?token=<firebase_id_token>
and send batches of editor events.  Events are persisted to the DB.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import AsyncSessionFactory as AsyncSessionLocal
from src.config.firebase import auth as firebase_auth
from src.repositories.session_repository import session_repo
from src.repositories.user_repository import user_repo

logger = structlog.get_logger()

ws_router = APIRouter(tags=["websocket"])

# ── Connection manager ────────────────────────────────────────────────────────

class ConnectionManager:
    """Tracks active WebSocket connections keyed by session_id."""

    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}

    def register(self, session_id: str, ws: WebSocket) -> None:
        self._connections[session_id] = ws

    def unregister(self, session_id: str) -> None:
        self._connections.pop(session_id, None)

    def is_connected(self, session_id: str) -> bool:
        return session_id in self._connections


manager = ConnectionManager()


# ── Event buffer ──────────────────────────────────────────────────────────────

class EventBuffer:
    """Accumulates events and flushes them to the DB in batches."""

    FLUSH_SIZE = 50
    FLUSH_INTERVAL = 2.0  # seconds

    def __init__(
        self,
        session_id: uuid.UUID,
        db_factory: Any,
    ) -> None:
        self._session_id = session_id
        self._db_factory = db_factory
        self._events: list[dict] = []
        self._lock = asyncio.Lock()
        self._flush_task: asyncio.Task | None = None

    def start(self) -> None:
        self._flush_task = asyncio.create_task(self._periodic_flush())

    async def add(self, events: list[dict]) -> None:
        async with self._lock:
            self._events.extend(events)
            if len(self._events) >= self.FLUSH_SIZE:
                await self._flush_locked()

    async def flush(self) -> None:
        async with self._lock:
            await self._flush_locked()

    async def stop(self) -> None:
        if self._flush_task:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except asyncio.CancelledError:
                pass
        await self.flush()

    async def _periodic_flush(self) -> None:
        while True:
            await asyncio.sleep(self.FLUSH_INTERVAL)
            await self.flush()

    async def _flush_locked(self) -> None:
        if not self._events:
            return
        batch = self._events[:]
        self._events = []
        try:
            async with self._db_factory() as db:
                await session_repo.append_events(db, self._session_id, batch)
                await db.commit()
        except Exception:
            logger.exception("event_flush_failed", session_id=str(self._session_id))
            # Put events back so they aren't lost entirely
            self._events = batch + self._events


# ── WebSocket handler ─────────────────────────────────────────────────────────

@ws_router.websocket("/ws/session/{session_id}")
async def session_websocket(
    websocket: WebSocket,
    session_id: uuid.UUID,
) -> None:
    """Accept editor events from the client and persist them.

    Authentication: pass Firebase ID token as query param ?token=<token>
    """
    # 1. Authenticate via query param token
    token = websocket.query_params.get("token", "")
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        decoded = firebase_auth.verify_id_token(token)
        firebase_uid = decoded["uid"]
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # 2. Verify session ownership
    async with AsyncSessionLocal() as db:
        user = await user_repo.get_by_firebase_uid(db, firebase_uid)
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        session = await session_repo.get_by_id(db, session_id)
        if not session or session.user_id != firebase_uid:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        if session.status != "active":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    await websocket.accept()
    manager.register(str(session_id), websocket)
    buffer = EventBuffer(session_id, AsyncSessionLocal)
    buffer.start()

    logger.info("ws_connected", session_id=str(session_id), uid=firebase_uid)

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "event")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            if msg_type == "end":
                # Client signals session is over — flush remaining events
                break

            # msg_type == "events" or "event"
            raw_events: list[dict] = data.get("events") or ([data] if "seq" in data else [])
            if not raw_events:
                continue

            normalized: list[dict] = []
            for ev in raw_events:
                normalized.append(
                    {
                        "seq": ev.get("seq", 0),
                        "event_type": ev.get("event_type", "RAW_CHANGE"),
                        "payload": ev.get("payload"),
                        "ts": datetime.fromisoformat(ev["ts"])
                        if isinstance(ev.get("ts"), str)
                        else datetime.now(timezone.utc),
                    }
                )
            await buffer.add(normalized)

            last_seq = normalized[-1]["seq"]
            await websocket.send_json({"type": "ack", "seq": last_seq})

    except WebSocketDisconnect:
        logger.info("ws_disconnected", session_id=str(session_id))
    except Exception:
        logger.exception("ws_error", session_id=str(session_id))
    finally:
        await buffer.stop()
        manager.unregister(str(session_id))
        logger.info("ws_closed", session_id=str(session_id))
