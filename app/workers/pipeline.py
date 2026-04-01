"""
Processing pipeline orchestrator.
Provides a single entry point to (re)process an invoice through the full pipeline.
"""

from celery import chain

from app.workers.celery_app import celery_app
from app.workers.ocr_processing import run_ocr
from app.workers.ai_matching import run_ai_matching
from app.workers.validation import run_validation
from app.workers.approval_workflow import route_for_approval


@celery_app.task(name="app.workers.pipeline.process_invoice_pipeline")
def process_invoice_pipeline(invoice_id: int):
    """
    Kick off the full processing pipeline for an invoice.
    Each step triggers the next on success — failures are retried independently.
    """
    run_ocr.delay(invoice_id)


@celery_app.task(name="app.workers.pipeline.requeue_invoice")
def requeue_invoice(invoice_id: int):
    """
    Re-queue a failed/errored invoice back to the start of the pipeline.
    Resets status to RECEIVED and restarts OCR.
    """
    import asyncio
    from app.core.database import AsyncSessionLocal
    from app.models.invoice import InvoiceStatus
    from app.services.invoice_service import transition_status

    async def _reset():
        async with AsyncSessionLocal() as db:
            await transition_status(db, invoice_id, InvoiceStatus.RECEIVED)
            await db.commit()

    asyncio.run(_reset())
    process_invoice_pipeline.delay(invoice_id)
