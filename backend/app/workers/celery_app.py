"""
Celery application instance. Run with:
  celery -A app.workers.celery_app worker --loglevel=info --concurrency=2 -Q rendering
  celery -A app.workers.celery_app flower   # optional monitoring UI
"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "auto_video_creator",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.pipeline_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,  # one render job per worker slot at a time (GPU-bound work)
    task_soft_time_limit=settings.RENDER_TASK_SOFT_TIME_LIMIT,
    task_time_limit=settings.RENDER_TASK_HARD_TIME_LIMIT,
    task_default_queue="rendering",
    broker_connection_retry_on_startup=True,
)
