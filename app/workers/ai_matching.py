"""
AI matching worker.
Uses extracted OCR text to:
1. Extract structured invoice fields via LLM
2. Match vendor in database
3. Suggest GL codes for line items
4. Trigger validation
"""

import asyncio
import logging
from datetime import date

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.ai_matching.run_ai_matching", bind=True, max_retries=3,
                 default_retry_delay=30)
def run_ai_matching(self, invoice_id: int):
    try:
        asyncio.run(_run_matching_async(invoice_id))
    except Exception as exc:
        logger.error("AI matching failed for invoice %d: %s", invoice_id, exc)
        raise self.retry(exc=exc)


async def _run_matching_async(invoice_id: int):
    from app.core.database import AsyncSessionLocal
    from app.integrations.ai_client import extract_invoice_fields, suggest_gl_codes
    from app.models.invoice import InvoiceStatus
    from app.services.document_service import get_document
    from app.services.invoice_service import get_invoice, transition_status
    from app.services.vendor_service import fuzzy_find_vendor
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        invoice = await get_invoice(db, invoice_id)
        await transition_status(db, invoice_id, InvoiceStatus.PENDING_MATCH)
        await db.commit()

        # Get OCR text
        if not invoice.raw_document_id:
            return
        doc = await get_document(db, invoice.raw_document_id)
        raw_text = doc.ocr_text or ""

        # AI extraction
        extraction = extract_invoice_fields(raw_text)
        logger.info("AI extraction for invoice %d: confidence=%.2f", invoice_id, extraction.get("confidence", 0))

        # Update invoice with extracted fields
        async with AsyncSessionLocal() as db2:
            inv = await get_invoice(db2, invoice_id)
            inv.invoice_number = extraction.get("invoice_number") or inv.invoice_number
            inv.extracted_vendor_name = extraction.get("vendor_name")
            inv.extracted_vendor_tax_id = extraction.get("vendor_tax_id")
            inv.extraction_confidence = extraction.get("confidence", 0.0)

            # Parse dates
            for date_field in ("invoice_date", "due_date"):
                raw_date = extraction.get(date_field)
                if raw_date:
                    try:
                        setattr(inv, date_field, date.fromisoformat(raw_date))
                    except ValueError:
                        pass

            for amount_field in ("subtotal", "tax_amount", "total_amount"):
                val = extraction.get(amount_field)
                if val is not None:
                    setattr(inv, amount_field, float(val))

            # Vendor matching
            vendor_name = extraction.get("vendor_name", "")
            vendor_tax_id = extraction.get("vendor_tax_id")
            if vendor_name:
                vendor = await fuzzy_find_vendor(db2, vendor_name, vendor_tax_id)
                if vendor:
                    inv.vendor_id = vendor.id
                    inv.match_confidence = 0.8  # heuristic

            # Create/update line items from extraction
            extracted_lines = extraction.get("line_items", [])
            if extracted_lines:
                from app.models.line_item import LineItem
                # Clear existing AI-populated lines and rebuild
                existing = await db2.execute(
                    select(LineItem).where(LineItem.invoice_id == invoice_id)
                )
                for li in existing.scalars().all():
                    await db2.delete(li)
                await db2.flush()

                for i, item in enumerate(extracted_lines):
                    li = LineItem(
                        invoice_id=invoice_id,
                        line_number=item.get("line_number", i + 1),
                        description=item.get("description"),
                        quantity=item.get("quantity"),
                        unit_price=item.get("unit_price"),
                        amount=item.get("amount"),
                        tax_code=item.get("tax_code"),
                    )
                    db2.add(li)

                # GL code suggestions
                from app.models.gl_code import GLCode
                gl_result = await db2.execute(select(GLCode).where(GLCode.is_active == True).limit(100))
                gl_codes = [{"code": g.code, "description": g.description} for g in gl_result.scalars().all()]
                suggestions = suggest_gl_codes(extracted_lines, gl_codes)

                await db2.flush()

                # Apply GL suggestions
                lines_result = await db2.execute(
                    select(LineItem).where(LineItem.invoice_id == invoice_id).order_by(LineItem.line_number)
                )
                lines = lines_result.scalars().all()
                for suggestion in suggestions:
                    idx = suggestion.get("line_index", 0)
                    if idx < len(lines) and suggestion.get("suggested_gl_code"):
                        gl_res = await db2.execute(
                            select(GLCode).where(GLCode.code == suggestion["suggested_gl_code"])
                        )
                        gl = gl_res.scalar_one_or_none()
                        if gl:
                            lines[idx].gl_code_id = gl.id

            await db2.commit()

    # Trigger validation
    from app.workers.validation import run_validation
    run_validation.delay(invoice_id)
