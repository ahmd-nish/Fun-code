import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.problem import Problem


class ProblemRepository:
    """Data access layer for Problem."""

    async def get_all_active(
        self,
        db: AsyncSession,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Problem]:
        result = await db.execute(
            select(Problem)
            .where(Problem.is_active.is_(True))
            .order_by(Problem.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def get_by_slug(self, db: AsyncSession, slug: str) -> Problem | None:
        result = await db.execute(
            select(Problem).where(Problem.slug == slug, Problem.is_active.is_(True))
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, db: AsyncSession, problem_id: uuid.UUID) -> Problem | None:
        result = await db.execute(
            select(Problem).where(Problem.id == problem_id)
        )
        return result.scalar_one_or_none()

    async def create(self, db: AsyncSession, **kwargs: object) -> Problem:
        problem = Problem(**kwargs)
        db.add(problem)
        await db.flush()
        await db.refresh(problem)
        return problem


problem_repo = ProblemRepository()
