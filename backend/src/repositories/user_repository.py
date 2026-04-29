from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User, UserRole


class UserRepository:
    """Data access layer for User — pure DB queries, zero business logic."""

    async def get_by_firebase_uid(self, db: AsyncSession, firebase_uid: str) -> User | None:
        result = await db.execute(
            select(User).where(User.firebase_uid == firebase_uid, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        result = await db.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        db: AsyncSession,
        limit: int = 20,
        offset: int = 0,
    ) -> list[User]:
        result = await db.execute(
            select(User)
            .where(User.deleted_at.is_(None))
            .order_by(User.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def count(self, db: AsyncSession) -> int:
        from sqlalchemy import func
        result = await db.execute(
            select(func.count()).select_from(User).where(User.deleted_at.is_(None))
        )
        return result.scalar_one()

    async def create_from_firebase(
        self,
        db: AsyncSession,
        *,
        firebase_uid: str,
        email: str,
        full_name: str | None = None,
        role: UserRole = UserRole.USER,
    ) -> User:
        user = User(
            firebase_uid=firebase_uid,
            email=email,
            full_name=full_name,
            role=role,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user

    async def update(self, db: AsyncSession, user: User, **fields: object) -> User:
        for key, value in fields.items():
            setattr(user, key, value)
        await db.flush()
        await db.refresh(user)
        return user

    async def soft_delete(self, db: AsyncSession, user: User) -> User:
        from datetime import datetime, timezone
        user.deleted_at = datetime.now(timezone.utc)
        await db.flush()
        return user


user_repo = UserRepository()
