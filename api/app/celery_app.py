"""
Celery application for background tasks.
Tasks: PDF generation, email notifications, overtime checks, cleanup jobs.
"""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "huey",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/New_York",  # DSU timezone
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,  # Re-deliver tasks if worker crashes
    worker_prefetch_multiplier=1,  # One task at a time for reliability
)

# ── Scheduled Tasks (Celery Beat) ────────────────────────
celery_app.conf.beat_schedule = {
    # Clean up expired JWT blocklist entries (daily at 3 AM)
    "cleanup-jwt-blocklist": {
        "task": "app.tasks.cleanup_expired_blocklist",
        "schedule": crontab(hour=3, minute=0),
    },
    # Clean up expired refresh tokens (daily at 3:15 AM)
    "cleanup-refresh-tokens": {
        "task": "app.tasks.cleanup_expired_refresh_tokens",
        "schedule": crontab(hour=3, minute=15),
    },
    # Check for overtime (weekdays at 4 PM)
    "overtime-check": {
        "task": "app.tasks.check_overtime_alerts",
        "schedule": crontab(hour=16, minute=0, day_of_week="1-5"),
    },
}
