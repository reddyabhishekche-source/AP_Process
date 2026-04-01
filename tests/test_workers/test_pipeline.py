"""
Tests for the pipeline orchestration logic (no Celery broker needed — tasks called directly).
"""

import pytest

from app.models.invoice import Invoice, InvoiceSourceChannel, InvoiceStatus
from app.models.document import Document
from app.services.invoice_service import get_invoice


@pytest.mark.asyncio
async def test_transition_to_ocr_processing(db):
    """Simulates the first pipeline step: RECEIVED → OCR_PROCESSING."""
    invoice = Invoice(
        status=InvoiceStatus.RECEIVED,
        source_channel=InvoiceSourceChannel.EMAIL,
        currency="USD",
    )
    db.add(invoice)
    await db.flush()

    from app.services.invoice_service import transition_status
    updated = await transition_status(db, invoice.id, InvoiceStatus.OCR_PROCESSING)
    assert updated.status == InvoiceStatus.OCR_PROCESSING


@pytest.mark.asyncio
async def test_full_happy_path_transitions(db):
    """Walk through all valid transitions on a no-PO invoice."""
    invoice = Invoice(
        status=InvoiceStatus.RECEIVED,
        source_channel=InvoiceSourceChannel.MANUAL_UPLOAD,
        currency="USD",
    )
    db.add(invoice)
    await db.flush()
    iid = invoice.id

    from app.services.invoice_service import transition_status

    steps = [
        InvoiceStatus.OCR_PROCESSING,
        InvoiceStatus.PENDING_MATCH,
        InvoiceStatus.PENDING_VALIDATION,
        InvoiceStatus.PENDING_APPROVAL,
        InvoiceStatus.APPROVED,
        InvoiceStatus.SYNCED_TO_ERP,
    ]
    for step in steps:
        inv = await transition_status(db, iid, step)
        assert inv.status == step
