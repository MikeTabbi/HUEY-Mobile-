"""
Celery background tasks.
These run asynchronously outside the request/response cycle.
"""

from app.celery_app import celery_app


@celery_app.task(name="app.tasks.cleanup_expired_blocklist")
def cleanup_expired_blocklist():
    """Remove expired JTIs from the jwt_blocklist table."""
    # TODO: Implement with sync SQLAlchemy session
    pass


@celery_app.task(name="app.tasks.cleanup_expired_refresh_tokens")
def cleanup_expired_refresh_tokens():
    """Remove expired and revoked refresh tokens."""
    # TODO: Implement
    pass


@celery_app.task(name="app.tasks.check_overtime_alerts")
def check_overtime_alerts():
    """Check for employees approaching weekly hour limits."""
    # TODO: Implement
    pass


@celery_app.task(name="app.tasks.generate_timesheet_pdf")
def generate_timesheet_pdf(department_id: str, start_date: str, end_date: str):
    """Generate a PDF timesheet for a department."""
    # TODO: Implement with WeasyPrint
    pass


@celery_app.task(name="app.tasks.generate_service_transcript_pdf")
def generate_service_transcript_pdf(student_id: str):
    """Generate a PDF service transcript for a student."""
    # TODO: Implement with WeasyPrint
    pass
