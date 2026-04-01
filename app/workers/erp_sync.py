"""
ERP sync worker — posts approved invoices to ERP with retry.
"""

import asyncio
import logging

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.workers.erp_sync.sync_to_erp",
    bind=True,
    max_retries=5,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def sync_to_erp(self, invoice_id: int):
    try:
        erp_id = asyncio.run(_sync_async(invoice_id))
        logger.info("Invoice %d synced to ERP: %s", invoice_id, erp_id)
    except Exception as exc:
        logger.error("ERP sync failed for invoice %d: %s", invoice_id, exc)
        raise


async def _sync_async(invoice_id: int) -> str:
    from app.core.database import AsyncSessionLocal
    from app.services.erp_sync_service import sync_invoice_to_erp

    async with AsyncSessionLocal() as db:
        erp_id = await sync_invoice_to_erp(db, invoice_id)
        await db.commit()
        return erp_id
