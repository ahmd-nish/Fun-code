import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ForbiddenError, NotFoundError
from src.models.user import User, UserRole
from src.repositories.user_repository import user_repo
from src.schemas.common import Page, PageParams
from src.schemas.users import UserDetailResponse, UserListResponse, UserUpdate


class UserService:
    """User management business logic."""

    async def get(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        requesting_user: User,
    ) -> User:
        """Get a user by ID. Users can only view themselves; admins see all.

        Raises:
            NotFoundError: User does not exist.
            ForbiddenError: Requesting user is not allowed to view this user.
        """
        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundError("User not found.")
        if user.id != requesting_user.id and not requesting_user.is_admin:
            raise ForbiddenError()
        return user

    async def list(
        self,
        db: AsyncSession,
        params: PageParams,
    ) -> Page[UserListResponse]:
        """Paginated list of all active users. Admin only."""
        total = await user_repo.count(db)
        users = await user_repo.get_all(db, limit=params.page_size, offset=params.offset)
        items = [UserListResponse.model_validate(u) for u in users]
        return Page.create(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
        )

    async def update(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        data: UserUpdate,
        requesting_user: User,
    ) -> User:
        """Update a user's profile fields.

        Raises:
            NotFoundError: User does not exist.
            ForbiddenError: Cannot edit another user unless admin.
        """
        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundError("User not found.")
        if user.id != requesting_user.id and not requesting_user.is_admin:
            raise ForbiddenError()

        updates = data.model_dump(exclude_unset=True)
        if updates:
            await user_repo.update(db, user, **updates)
        return user

    async def change_role(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        new_role: UserRole,
        requesting_user: User,
    ) -> User:
        """Change a user's role. Superuser only.

        Raises:
            NotFoundError: User does not exist.
            ForbiddenError: Requesting user is not a superuser.
        """
        if not requesting_user.is_superuser:
            raise ForbiddenError()

        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundError("User not found.")

        return await user_repo.update(db, user, role=new_role)

    async def delete(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        requesting_user: User,
    ) -> None:
        """Soft-delete a user account.

        Raises:
            NotFoundError: User does not exist.
            ForbiddenError: Cannot delete another user unless admin.
        """
        user = await user_repo.get_by_id(db, user_id)
        if not user:
            raise NotFoundError("User not found.")
        if user.id != requesting_user.id and not requesting_user.is_admin:
            raise ForbiddenError()

        await user_repo.soft_delete(db, user)


user_service = UserService()
