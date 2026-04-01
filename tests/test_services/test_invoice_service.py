import pytest

from app.core.exceptions import DuplicateInvoiceError, InvalidStatusTransitionError
from app.models.invoice import InvoiceStatus
from app.models.vendor import Vendor
from app.schemas.invoice import InvoiceCreate
from app.services import invoice_service


@pytest.mark.asyncio
async def test_create_invoice(db):
    data = InvoiceCreate(invoice_number="SVC-001", currency="USD", total_amount=500.0)
    invoice = await invoice_service.create_invoice(db, data)
    assert invoice.id is not None
    assert invoice.status == InvoiceStatus.RECEIVED


@pytest.mark.asyncio
async def test_duplicate_raises(db):
    vendor = Vendor(legal_name="DupVendor", currency="USD")
    db.add(vendor)
    await db.flush()

    await invoice_service.create_invoice(
        db, InvoiceCreate(invoice_number="DUP-001", vendor_id=vendor.id, currency="USD")
    )
    with pytest.raises(DuplicateInvoiceError):
        await invoice_service.create_invoice(
            db, InvoiceCreate(invoice_number="DUP-001", vendor_id=vendor.id, currency="USD")
        )


@pytest.mark.asyncio
async def test_valid_status_transition(db):
    data = InvoiceCreate(currency="USD")
    invoice = await invoice_service.create_invoice(db, data)
    updated = await invoice_service.transition_status(db, invoice.id, InvoiceStatus.OCR_PROCESSING)
    assert updated.status == InvoiceStatus.OCR_PROCESSING


@pytest.mark.asyncio
async def test_invalid_status_transition_raises(db):
    data = InvoiceCreate(currency="USD")
    invoice = await invoice_service.create_invoice(db, data)
    with pytest.raises(InvalidStatusTransitionError):
        await invoice_service.transition_status(db, invoice.id, InvoiceStatus.APPROVED)


@pytest.mark.asyncio
async def test_validate_math_mismatch(db):
    from app.models.line_item import LineItem
    data = InvoiceCreate(currency="USD", subtotal=100.0, total_amount=100.0)
    invoice = await invoice_service.create_invoice(db, data)
    # Add a line item that doesn't match
    li = LineItem(invoice_id=invoice.id, description="Item", amount=200.0)
    db.add(li)
    await db.flush()

    await db.refresh(invoice)
    errors = await invoice_service.validate_math(invoice)
    assert len(errors) > 0
    assert "Subtotal mismatch" in errors[0]


@pytest.mark.asyncio
async def test_validate_math_ok(db):
    from app.models.line_item import LineItem
    data = InvoiceCreate(currency="USD", subtotal=100.0, tax_amount=10.0, total_amount=110.0)
    invoice = await invoice_service.create_invoice(db, data)
    li = LineItem(invoice_id=invoice.id, description="Item", amount=100.0)
    db.add(li)
    await db.flush()
    await db.refresh(invoice)
    errors = await invoice_service.validate_math(invoice)
    assert errors == []
