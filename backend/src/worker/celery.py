"""Celery application factory."""

from celery import Celery

from src.config.settings import settings

celery_app = Celery(
    "startitup",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "src.worker.tasks.email_tasks",
        "src.worker.tasks.eval_tasks",
    ],
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Reliability
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    # Results
    result_expires=3600,
    # Timezone
    timezone="UTC",
    enable_utc=True,
)
