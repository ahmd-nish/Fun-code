"""FastAPI dependency for Firebase-authenticated users.

The frontend sends a Firebase ID token as `Authorization: Bearer <token>`.
We verify it server-side with Firebase Admin, then look up (or auto-provision)
the User row in our DB.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin.exceptions import FirebaseError
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.firebase import auth as firebase_auth
from src.config.database import get_db
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.models.user import User, UserRole
from src.repositories.user_repository import user_repo

bearer_scheme = HTTPBearer(auto_error=False)


class InvalidToken(UnauthorizedError):
    code = "INVALID_TOKEN"
    message = "Token is invalid or expired."


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Verify the Firebase ID token and return the authenticated User row.

    If the user exists in Firebase but not in our DB yet (first login),
    a new User row is auto-provisioned.

    Raises:
        InvalidToken: Missing, malformed, or expired token.
    """
    if not credentials:
        raise InvalidToken("No authorization token provided.")

    try:
        decoded = firebase_auth.verify_id_token(credentials.credentials)
    except (FirebaseError, ValueError):
        raise InvalidToken()

    firebase_uid: str = decoded["uid"]
    email: str = decoded.get("email", "")

    # Auto-provision user on first Firebase login
    user = await user_repo.get_by_firebase_uid(db, firebase_uid)
    if user is None:
        user = await user_repo.create_from_firebase(
            db,
            firebase_uid=firebase_uid,
            email=email,
            full_name=decoded.get("name"),
        )

    if not user.is_active:
        raise InvalidToken("Account is disabled.")

    return user


async def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current user to be an admin or superuser."""
    if not current_user.is_admin:
        raise ForbiddenError()
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require the current user to be a superuser."""
    if not current_user.is_superuser:
        raise ForbiddenError()
    return current_user
