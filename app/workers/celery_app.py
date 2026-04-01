from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "ap_process",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.email_ingestion",
        "app.workers.ocr_processing",
        "app.workers.ai_matching",
        "app.workers.validation",
        "app.workers.approval_workflow",
        "app.workers.erp_sync",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.workers.email_ingestion.*": {"queue": "ingestion"},
        "app.workers.ocr_processing.*": {"queue": "ocr"},
        "app.workers.ai_matching.*": {"queue": "ai"},
        "app.workers.validation.*": {"queue": "validation"},
        "app.workers.approval_workflow.*": {"queue": "approval"},
        "app.workers.erp_sync.*": {"queue": "erp"},
    },
    beat_schedule={
        "poll-email-inbox": {
            "task": "app.workers.email_ingestion.poll_email_inbox",
            "schedule": settings.imap_poll_interval_seconds,
        },
        "escalate-overdue-approvals": {
            "task": "app.workers.approval_workflow.escalate_overdue_approvals",
            "schedule": crontab(minute=0, hour="*"),  # hourly
        },
    },
)
