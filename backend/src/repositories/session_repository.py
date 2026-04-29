import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.event import Event
from src.models.report import Report, ReportStatus
from src.models.run import Run
from src.models.session import Session, SessionStatus


class SessionRepository:
    """Data access layer for Session, Event, Run, and Report."""

    # ── Session ───────────────────────────────────────────────────────────────

    async def create(
        self,
        db: AsyncSession,
        *,
        user_id: str,
        problem_id: uuid.UUID,
        language: str = "python",
    ) -> Session:
        now = datetime.now(timezone.utc)
        session = Session(
            user_id=user_id,
            problem_id=problem_id,
            language=language,
            status=SessionStatus.ACTIVE,
            started_at=now,
        )
        db.add(session)
        await db.flush()
        await db.refresh(session)
        return session

    async def get_by_id(self, db: AsyncSession, session_id: uuid.UUID) -> Session | None:
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        return result.scalar_one_or_none()

    async def get_user_sessions(
        self,
        db: AsyncSession,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> list[Session]:
        result = await db.execute(
            select(Session)
            .where(Session.user_id == user_id)
            .order_by(Session.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def end_session(
        self,
        db: AsyncSession,
        session: Session,
        final_code: str | None = None,
    ) -> Session:
        session.status = SessionStatus.COMPLETED
        session.ended_at = datetime.now(timezone.utc)
        if final_code is not None:
            session.final_code = final_code
        await db.flush()
        await db.refresh(session)
        return session

    async def count_runs(self, db: AsyncSession, session_id: uuid.UUID) -> int:
        from sqlalchemy import func
        result = await db.execute(
            select(func.count()).select_from(Run).where(Run.session_id == session_id)
        )
        return result.scalar_one()

    # ── Event ─────────────────────────────────────────────────────────────────

    async def append_events(
        self,
        db: AsyncSession,
        session_id: uuid.UUID,
        events: list[dict],
    ) -> None:
        """Bulk-insert a batch of editor events (append-only)."""
        for ev in events:
            db.add(
                Event(
                    session_id=session_id,
                    seq=ev["seq"],
                    event_type=ev["event_type"],
                    payload=ev.get("payload"),
                    ts=ev["ts"],
                )
            )
        await db.flush()

    async def get_events(
        self,
        db: AsyncSession,
        session_id: uuid.UUID,
    ) -> list[Event]:
        result = await db.execute(
            select(Event)
            .where(Event.session_id == session_id)
            .order_by(Event.seq.asc())
        )
        return list(result.scalars().all())

    # ── Run ───────────────────────────────────────────────────────────────────

    async def create_run(
        self,
        db: AsyncSession,
        *,
        session_id: uuid.UUID,
        language: str,
        code: str,
        stdin: str = "",
        stdout: str = "",
        stderr: str = "",
        exit_code: int = -1,
        duration_ms: int = 0,
    ) -> Run:
        # Determine next seq
        count = await self.count_runs(db, session_id)
        run = Run(
            session_id=session_id,
            seq=count + 1,
            language=language,
            code=code,
            stdin=stdin or None,
            stdout=stdout or None,
            stderr=stderr or None,
            exit_code=exit_code,
            duration_ms=duration_ms,
            ts=datetime.now(timezone.utc),
        )
        db.add(run)
        await db.flush()
        await db.refresh(run)
        return run

    # ── Report ────────────────────────────────────────────────────────────────

    async def get_report(self, db: AsyncSession, session_id: uuid.UUID) -> Report | None:
        result = await db.execute(
            select(Report).where(Report.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def create_report(self, db: AsyncSession, session_id: uuid.UUID) -> Report:
        report = Report(session_id=session_id, status=ReportStatus.PENDING)
        db.add(report)
        await db.flush()
        await db.refresh(report)
        return report

    async def update_report(
        self,
        db: AsyncSession,
        report: Report,
        *,
        status: ReportStatus,
        content: dict | None = None,
        generated_at: datetime | None = None,
    ) -> Report:
        report.status = status
        if content is not None:
            report.content = content
        if generated_at is not None:
            report.generated_at = generated_at
        await db.flush()
        await db.refresh(report)
        return report


session_repo = SessionRepository()
