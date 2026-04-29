"""Aggregates all v1 routers into a single APIRouter."""

from fastapi import APIRouter

from src.api.v1.auth.router import router as auth_router
from src.api.v1.problems.router import router as problems_router
from src.api.v1.sessions.router import router as sessions_router
from src.api.v1.users.router import router as users_router

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(auth_router)
v1_router.include_router(users_router)
v1_router.include_router(problems_router)
v1_router.include_router(sessions_router)
