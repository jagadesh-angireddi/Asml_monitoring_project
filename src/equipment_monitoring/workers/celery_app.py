
from celery import Celery

from equipment_monitoring.core.config import settings
from datetime import timedelta


celery_app = Celery(
    "equipment_monitoring",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["equipment_monitoring.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
    "dispatch-due-equipment-tasks": {
        "task": "equipment_monitoring.dispatch_due_tasks",
        "schedule": timedelta(seconds=30),
        },
    },
)
