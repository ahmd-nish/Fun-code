import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies.auth import get_current_admin, get_current_user
from src.dependencies.database import get_db
from src.models.user import User
from src.schemas.common import Page, PageParams
from src.schemas.users import UserDetailResponse, UserListResponse, UserRoleUpdate, UserUpdate
from src.services.user_service import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "",
    response_model=Page[UserListResponse],
    summary="List all users (admin only)",
)
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
) -> Page[UserListResponse]:
    return await user_service.list(db, PageParams(page=page, page_size=page_size))


@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
    summary="Get a user by ID",
)
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    return await user_service.get(db, user_id, current_user)


@router.patch(
    "/{user_id}",
    response_model=UserDetailResponse,
    summary="Update a user's profile",
)
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    return await user_service.update(db, user_id, data, current_user)


@router.patch(
    "/{user_id}/role",
    response_model=UserDetailResponse,
    summary="Change a user's role (superuser only)",
)
async def change_role(
    user_id: uuid.UUID,
    data: UserRoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    return await user_service.change_role(db, user_id, data.role, current_user)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete a user",
)
async def delete_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    await user_service.delete(db, user_id, current_user)
