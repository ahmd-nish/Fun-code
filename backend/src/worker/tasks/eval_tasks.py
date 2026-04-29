"""Celery tasks for async session evaluation."""

import asyncio
import uuid

import structlog

from src.worker.celery import celery_app

logger = structlog.get_logger()


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    name="eval.evaluate_session",
)
def evaluate_session(self, session_id_str: str) -> dict:
    """Run the EvaluatorAgent for a completed session.

    Args:
        session_id_str: UUID string of the session to evaluate.
    """
    session_id = uuid.UUID(session_id_str)
    logger.info("eval_task_started", session_id=session_id_str)

    async def _run() -> dict:
        from src.config.database import AsyncSessionLocal
        from src.agents.evaluator import evaluator

        async with AsyncSessionLocal() as db:
            return await evaluator.evaluate(session_id, db)

    try:
        result = asyncio.run(_run())
        logger.info("eval_task_done", session_id=session_id_str)
        return result
    except Exception as exc:
        logger.exception("eval_task_failed", session_id=session_id_str, error=str(exc))
        raise self.retry(exc=exc)
