"""
Validation worker.
Runs all business rule checks on an invoice before routing for approval.
"""

import asyncio
import logging

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.validation.run_validation", bind=True, max_retries=2)
def run_validation(self, invoice_id: int):
    try:
        asyncio.run(_run_validation_async(invoice_id))
    except Exception as exc:
        logger.error("Validation failed for invoice %d: %s", invoice_id, exc)
        raise self.retry(exc=exc)


async def _run_validation_async(invoice_id: int):
    from app.core.config import settings
    from app.core.database import AsyncSessionLocal
    from app.models.invoice import InvoiceStatus
    from app.services.invoice_service import (
        check_duplicate,
        get_invoice,
        transition_status,
        validate_math,
    )

    async with AsyncSessionLocal() as db:
        invoice = await get_invoice(db, invoice_id)
        await transition_status(db, invoice_id, InvoiceStatus.PENDING_VALIDATION)
        await db.commit()

    errors: list[str] = []
    warnings: list[str] = []

    async with AsyncSessionLocal() as db:
        invoice = await get_invoice(db, invoice_id)

        # Required fields
        if not invoice.invoice_number:
            errors.append("Missing invoice number")
        if not invoice.vendor_id:
            errors.append("Vendor could not be matched")
        if not invoice.total_amount:
            errors.append("Missing total amount")
        if not invoice.invoice_date:
            warnings.append("Missing invoice date")

        # Math validation
        math_errors = await validate_math(invoice)
        errors.extend(math_errors)

        # Duplicate check
        if invoice.invoice_number and invoice.vendor_id:
            from sqlalchemy import select
            from app.models.invoice import Invoice
            result = await db.execute(
                select(Invoice.id).where(
                    Invoice.invoice_number == invoice.invoice_number,
                    Invoice.vendor_id == invoice.vendor_id,
                    Invoice.status != InvoiceStatus.REJECTED,
                    Invoice.id != invoice_id,
                )
            )
            if result.scalar_one_or_none():
                errors.append(f"Duplicate invoice: {invoice.invoice_number} already exists for this vendor")

        # Low confidence → route for human review
        if invoice.extraction_confidence and invoice.extraction_confidence < 0.6:
            errors.append(f"Low OCR confidence: {invoice.extraction_confidence:.2f}")

        # PO matching
        if invoice.po_id:
            matched, discrepancies = await _check_po_tolerance(db, invoice)
            if not matched:
                errors.extend(discrepancies)

        if errors:
            reason = "; ".join(errors)
            await transition_status(db, invoice_id, InvoiceStatus.PENDING_REVIEW, exception_reason=reason)
            await db.commit()
            logger.warning("Invoice %d routed for review: %s", invoice_id, reason)

            # Notify AP team
            from app.services.notification_service import notify_invoice_exception
            notify_invoice_exception("ap-team@example.com", invoice_id, reason)
        else:
            await transition_status(db, invoice_id, InvoiceStatus.PENDING_APPROVAL)
            await db.commit()
            logger.info("Invoice %d passed validation → routing for approval", invoice_id)

            # Trigger approval routing
            from app.workers.approval_workflow import route_for_approval
            route_for_approval.delay(invoice_id)


async def _check_po_tolerance(db, invoice) -> tuple[bool, list[str]]:
    from app.core.config import settings
    from app.services.invoice_service import three_way_match
    tolerance = float(invoice.purchase_order.tolerance_pct) if invoice.purchase_order else settings.approval_tolerance_pct
    return await three_way_match(db, invoice, tolerance_pct=tolerance)
