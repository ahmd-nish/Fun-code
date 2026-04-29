"""Async email tasks executed by Celery workers."""

import structlog

from src.worker.celery import celery_app

log = structlog.get_logger()


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="email.send_welcome",
)
def send_welcome_email(self, *, user_id: str, email: str, full_name: str | None = None) -> None:
    """Send a welcome email to a newly registered user."""
    import asyncio

    from src.integrations.email import email_service

    try:
        asyncio.run(email_service.send_welcome(to=email, full_name=full_name))
        log.info("task_send_welcome_email_done", user_id=user_id, email=email)
    except Exception as exc:
        log.warning("task_send_welcome_email_failed", user_id=user_id, exc=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="email.send_password_reset",
)
def send_password_reset_email(self, *, user_id: str, email: str, reset_link: str) -> None:
    """Send a password-reset link to the user."""
    import asyncio

    from src.integrations.email import email_service

    try:
        asyncio.run(email_service.send_password_reset(to=email, reset_link=reset_link))
        log.info("task_send_password_reset_done", user_id=user_id, email=email)
    except Exception as exc:
        log.warning("task_send_password_reset_failed", user_id=user_id, exc=str(exc))
        raise self.retry(exc=exc)
