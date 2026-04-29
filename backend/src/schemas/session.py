import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.models.session import SessionStatus


class SessionCreate(BaseModel):
    problem_id: uuid.UUID
    language: str = Field(default="python", pattern="^(python|javascript|typescript|java|cpp|c|go|ruby|rust)$")


class SessionResponse(BaseModel):
    id: uuid.UUID
    user_id: str
    problem_id: uuid.UUID
    status: SessionStatus
    language: str
    started_at: datetime
    ended_at: datetime | None = None
    final_code: str | None = None

    model_config = {"from_attributes": True}


class SessionEndRequest(BaseModel):
    final_code: str = Field(..., description="Final code snapshot at session end")


class RunRequest(BaseModel):
    language: str = Field(default="python")
    code: str
    stdin: str = Field(default="")


class RunResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    seq: int
    language: str
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int | None = None
    duration_ms: int | None = None
    ts: datetime

    model_config = {"from_attributes": True}


class EditorEvent(BaseModel):
    """A single editor event sent over WebSocket."""
    seq: int
    event_type: str  # RAW_CHANGE, PASTE_LARGE, MASS_DELETE, IDLE_START, IDLE_END, etc.
    payload: dict | None = None
    ts: datetime


class WsMessage(BaseModel):
    """Envelope for WebSocket messages from client."""
    type: str  # "event" | "ping" | "end"
    events: list[EditorEvent] | None = None
