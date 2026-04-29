"""Problem endpoints — read-only catalog of coding problems."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies.auth import get_current_user
from src.dependencies.database import get_db
from src.models.user import User
from src.repositories.problem_repository import problem_repo
from src.schemas.report import ProblemDetail, ProblemSummary

router = APIRouter(prefix="/problems", tags=["problems"])


@router.get("", response_model=list[ProblemSummary], summary="List all active problems")
async def list_problems(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ProblemSummary]:
    problems = await problem_repo.get_all_active(db)
    return [ProblemSummary.model_validate(p) for p in problems]


@router.get("/{slug}", response_model=ProblemDetail, summary="Get problem details by slug")
async def get_problem(
    slug: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ProblemDetail:
    problem = await problem_repo.get_by_slug(db, slug)
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    return ProblemDetail.model_validate(problem)
