import uuid

from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import UnauthorizedError
from src.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from src.models.user import User
from src.repositories.user_repository import user_repo
from src.schemas.auth import LoginRequest, UserCreate


class EmailAlreadyExists(Exception):
    pass


class InvalidCredentials(UnauthorizedError):
    code = "INVALID_CREDENTIALS"
    message = "Incorrect email or password."


class InactiveAccount(Exception):
    pass


class InvalidToken(UnauthorizedError):
    code = "INVALID_TOKEN"
    message = "Token is invalid or expired."


class AuthService:
    """Authentication business logic — no HTTP, no direct DB access."""

    async def register(self, db: AsyncSession, data: UserCreate) -> User:
        """Register a new user account.

        Args:
            db: Active async database session.
            data: Validated registration payload.

        Returns:
            The newly created and persisted User.

        Raises:
            EmailAlreadyExists: If the email is already registered.
        """
        if await user_repo.get_by_email(db, data.email):
            raise EmailAlreadyExists(f"{data.email} is already registered.")

        return await user_repo.create(
            db,
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )

    async def login(
        self, db: AsyncSession, data: LoginRequest
    ) -> tuple[User, str, str]:
        """Authenticate a user and issue an access + refresh token pair.

        Args:
            db: Active async database session.
            data: Login credentials.

        Returns:
            (user, access_token, refresh_token)

        Raises:
            InvalidCredentials: Email unknown or password wrong.
            InactiveAccount: Account has been disabled.
        """
        user = await user_repo.get_by_email(db, data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise InvalidCredentials()

        if not user.is_active:
            raise InactiveAccount()

        subject = str(user.id)
        return user, create_access_token(subject), create_refresh_token(subject)

    async def refresh(self, db: AsyncSession, refresh_token: str) -> str:
        """Issue a new access token from a valid refresh token.

        Args:
            db: Active async database session.
            refresh_token: A signed refresh JWT.

        Returns:
            A new access token string.

        Raises:
            InvalidToken: If the refresh token is invalid, expired, or the user
                no longer exists / is disabled.
        """
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise InvalidToken()
            user_id = uuid.UUID(payload["sub"])
        except (JWTError, KeyError, ValueError):
            raise InvalidToken()

        user = await user_repo.get_by_id(db, user_id)
        if not user or not user.is_active:
            raise InvalidToken()

        return create_access_token(str(user.id))

    async def change_password(
        self,
        db: AsyncSession,
        user: User,
        current_password: str,
        new_password: str,
    ) -> None:
        """Verify the current password then update it to new_password.

        Raises:
            InvalidCredentials: If current_password is wrong.
        """
        if not verify_password(current_password, user.hashed_password):
            raise InvalidCredentials()

        await user_repo.update(db, user, hashed_password=hash_password(new_password))


auth_service = AuthService()
