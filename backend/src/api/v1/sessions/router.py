"""Session CRUD + code execution endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.dependencies.auth import get_current_user
from src.dependencies.database import get_db
from src.models.user import User
from src.repositories.problem_repository import problem_repo
from src.repositories.session_repository import session_repo
from src.schemas.report import ReportResponse
from src.schemas.session import (
    RunRequest,
    RunResponse,
    SessionCreate,
    SessionEndRequest,
    SessionResponse,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post(
    "",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new interview session",
)
async def create_session(
    data: SessionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionResponse:
    problem = await problem_repo.get_by_id(db, data.problem_id)
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")

    session = await session_repo.create(
        db,
        user_id=current_user.firebase_uid,
        problem_id=data.problem_id,
        language=data.language,
    )
    # Create a pending report row immediately so polling works from the start
    await session_repo.create_report(db, session.id)
    await db.commit()
    await db.refresh(session)
    return SessionResponse.model_validate(session)


@router.get("/{session_id}", response_model=SessionResponse, summary="Get session details")
async def get_session(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionResponse:
    session = await _get_owned_session(db, session_id, current_user)
    return SessionResponse.model_validate(session)


@router.post(
    "/{session_id}/end",
    response_model=SessionResponse,
    summary="End the interview session and trigger evaluation",
)
async def end_session(
    session_id: uuid.UUID,
    data: SessionEndRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionResponse:
    session = await _get_owned_session(db, session_id, current_user)
    if session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Session is not active",
        )

    session = await session_repo.end_session(db, session, final_code=data.final_code)
    await db.commit()

    # Trigger async evaluation
    from src.worker.tasks.eval_tasks import evaluate_session
    evaluate_session.delay(str(session.id))

    await db.refresh(session)
    return SessionResponse.model_validate(session)


@router.post(
    "/{session_id}/run",
    response_model=RunResponse,
    summary="Execute code via Piston and persist result",
)
async def run_code(
    session_id: uuid.UUID,
    data: RunRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RunResponse:
    session = await _get_owned_session(db, session_id, current_user)
    if session.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Session is not active",
        )

    from src.integrations.piston import piston_client
    result = await piston_client.execute(
        language=data.language or session.language,
        code=data.code,
        stdin=data.stdin,
    )

    run = await session_repo.create_run(
        db,
        session_id=session_id,
        language=data.language or session.language,
        code=data.code,
        stdin=data.stdin,
        stdout=result.stdout,
        stderr=result.stderr,
        exit_code=result.exit_code,
        duration_ms=result.duration_ms,
    )
    await db.commit()
    await db.refresh(run)
    return RunResponse.model_validate(run)


@router.get(
    "/{session_id}/report",
    response_model=ReportResponse,
    summary="Get the evaluation report for a session",
)
async def get_report(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportResponse:
    await _get_owned_session(db, session_id, current_user)

    report = await session_repo.get_report(db, session_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return ReportResponse.model_validate(report)


# ── helpers ───────────────────────────────────────────────────────────────────

async def _get_owned_session(
    db: AsyncSession,
    session_id: uuid.UUID,
    current_user: User,
):
    """Load a session and verify it belongs to the current user."""
    from src.models.session import Session
    session = await session_repo.get_by_id(db, session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if session.user_id != current_user.firebase_uid and not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return session
