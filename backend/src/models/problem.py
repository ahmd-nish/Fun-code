import uuid
from enum import StrEnum

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.config.database import Base
from src.models.base import TimestampMixin


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Problem(Base, TimestampMixin):
    """A coding problem that can be used in interview sessions."""

    __tablename__ = "problems"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(String(20), nullable=False)
    examples: Mapped[list | None] = mapped_column(JSON, nullable=True)
    constraints: Mapped[str | None] = mapped_column(Text, nullable=True)
    # dict keyed by language slug: {"python": "def solution():\n    pass"}
    starter_code: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    sessions: Mapped[list["Session"]] = relationship(  # noqa: F821
        back_populates="problem", lazy="raise"
    )

    def __repr__(self) -> str:
        return f"<Problem slug={self.slug} difficulty={self.difficulty}>"
