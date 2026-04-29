from enum import StrEnum

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from src.config.database import Base
from src.models.base import SoftDeleteMixin, TimestampMixin


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"
    SUPERUSER = "superuser"


class User(Base, TimestampMixin, SoftDeleteMixin):
    """Firebase-authenticated user. PK is firebase_uid (from Firebase ID token sub)."""

    __tablename__ = "users"

    firebase_uid: Mapped[str] = mapped_column(
        String(128), primary_key=True
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        String(20), default=UserRole.USER, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    @property
    def is_superuser(self) -> bool:
        return self.role == UserRole.SUPERUSER

    @property
    def is_admin(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.SUPERUSER)

    def __repr__(self) -> str:
        return f"<User uid={self.firebase_uid} email={self.email} role={self.role}>"
