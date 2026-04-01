"""
OCR processing worker.
Downloads the document, runs OCR, stores results, triggers AI matching.
"""

import asyncio
import logging

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.ocr_processing.run_ocr", bind=True, max_retries=3,
                 default_retry_delay=60)
def run_ocr(self, invoice_id: int):
    try:
        asyncio.run(_run_ocr_async(invoice_id))
    except Exception as exc:
        logger.error("OCR failed for invoice %d: %s", invoice_id, exc)
        raise self.retry(exc=exc)


async def _run_ocr_async(invoice_id: int):
    from app.core.database import AsyncSessionLocal
    from app.integrations.ocr_client import extract_text
    from app.integrations.s3_client import download_file
    from app.models.invoice import InvoiceStatus
    from app.services.invoice_service import get_invoice, transition_status
    from app.services.document_service import update_ocr_result
    import json

    async with AsyncSessionLocal() as db:
        invoice = await get_invoice(db, invoice_id)
        await transition_status(db, invoice_id, InvoiceStatus.OCR_PROCESSING)
        await db.commit()

        if not invoice.raw_document_id:
            logger.warning("Invoice %d has no document — skipping OCR", invoice_id)
            return

        from app.services.document_service import get_document
        doc = await get_document(db, invoice.raw_document_id)
        file_bytes = download_file(doc.storage_key)

        ocr_result = extract_text(file_bytes, doc.content_type)
        logger.info(
            "OCR complete for invoice %d: %d chars, confidence=%.2f",
            invoice_id, len(ocr_result.raw_text), ocr_result.confidence,
        )

        await update_ocr_result(
            db, doc.id, ocr_result.raw_text, json.dumps({"confidence": ocr_result.confidence})
        )
        await db.commit()

    # Trigger AI matching
    from app.workers.ai_matching import run_ai_matching
    run_ai_matching.delay(invoice_id)
