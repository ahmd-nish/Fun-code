from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from src.models.user import UserRole


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)


class UserRoleUpdate(BaseModel):
    """Admin-only: change a user's role."""
    role: UserRole


class UserResponse(BaseModel):
    """Standard user response — firebase_uid is the PK."""
    firebase_uid: str
    email: EmailStr
    full_name: str | None
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserListResponse(UserResponse):
    pass


class UserDetailResponse(UserResponse):
    updated_at: datetime
