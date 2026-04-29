"""Auth endpoints — Firebase-based.

Registration and login happen entirely on the client via the Firebase SDK.
This backend only needs:
  - POST /auth/firebase-sync  — upsert User row on first login
  - GET  /auth/me             — return current user profile
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies.auth import get_current_user
from src.dependencies.database import get_db
from src.models.user import User
from src.schemas.users import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/firebase-sync",
    response_model=UserResponse,
    summary="Upsert user row from Firebase ID token",
    description=(
        "Called by the frontend immediately after every Firebase sign-in. "
        "If the user already exists in our DB it is returned as-is; "
        "if not, a new row is auto-provisioned."
    ),
)
async def firebase_sync(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    # get_current_user already auto-provisions the User row if missing
    return current_user


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
async def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
