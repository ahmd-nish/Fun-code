import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.config.database import Base
from src.models.base import TimestampMixin


class SessionStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class Session(Base, TimestampMixin):
    """An interview session linking a user to a problem."""

    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(
        String(128), ForeignKey("users.firebase_uid", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("problems.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[SessionStatus] = mapped_column(
        String(20), default=SessionStatus.ACTIVE, nullable=False
    )
    language: Mapped[str] = mapped_column(String(50), default="python", nullable=False)
    final_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship(lazy="raise")  # noqa: F821
    problem: Mapped["Problem"] = relationship(back_populates="sessions", lazy="raise")
    events: Mapped[list["Event"]] = relationship(  # noqa: F821
        back_populates="session", lazy="raise", cascade="all, delete-orphan"
    )
    runs: Mapped[list["Run"]] = relationship(  # noqa: F821
        back_populates="session", lazy="raise", cascade="all, delete-orphan"
    )
    report: Mapped["Report | None"] = relationship(  # noqa: F821
        back_populates="session", lazy="raise", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Session id={self.id} user={self.user_id} status={self.status}>"
