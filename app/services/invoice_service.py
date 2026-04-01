from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    DuplicateInvoiceError,
    InvalidStatusTransitionError,
    NotFoundError,
    ValidationError,
)
from app.models.invoice import VALID_TRANSITIONS, Invoice, InvoiceStatus
from app.models.line_item import LineItem
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate


async def get_invoice(db: AsyncSession, invoice_id: int) -> Invoice:
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.line_items), selectinload(Invoice.approvals))
        .where(Invoice.id == invoice_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise NotFoundError("Invoice", invoice_id)
    return invoice


async def list_invoices(
    db: AsyncSession,
    status: InvoiceStatus | None = None,
    vendor_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Invoice], int]:
    query = select(Invoice).options(selectinload(Invoice.line_items))
    if status:
        query = query.where(Invoice.status == status)
    if vendor_id:
        query = query.where(Invoice.vendor_id == vendor_id)

    count_query = select(Invoice.id)
    if status:
        count_query = count_query.where(Invoice.status == status)
    if vendor_id:
        count_query = count_query.where(Invoice.vendor_id == vendor_id)

    total_result = await db.execute(count_query)
    total = len(total_result.scalars().all())

    query = query.offset((page - 1) * page_size).limit(page_size).order_by(Invoice.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all(), total


async def create_invoice(db: AsyncSession, data: InvoiceCreate) -> Invoice:
    if data.invoice_number and data.vendor_id:
        await _check_duplicate(db, data.invoice_number, data.vendor_id)

    invoice = Invoice(
        invoice_number=data.invoice_number,
        vendor_id=data.vendor_id,
        po_id=data.po_id,
        invoice_date=data.invoice_date,
        due_date=data.due_date,
        currency=data.currency,
        subtotal=data.subtotal,
        tax_amount=data.tax_amount,
        total_amount=data.total_amount,
        source_channel=data.source_channel,
    )
    db.add(invoice)
    await db.flush()

    for item_data in data.line_items:
        line = LineItem(invoice_id=invoice.id, **item_data.model_dump())
        db.add(line)

    await db.refresh(invoice)
    return invoice


async def update_invoice(db: AsyncSession, invoice_id: int, data: InvoiceUpdate) -> Invoice:
    invoice = await get_invoice(db, invoice_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(invoice, field, value)
    await db.flush()
    await db.refresh(invoice)
    return invoice


async def transition_status(
    db: AsyncSession, invoice_id: int, new_status: InvoiceStatus, exception_reason: str | None = None
) -> Invoice:
    invoice = await get_invoice(db, invoice_id)
    allowed = VALID_TRANSITIONS.get(invoice.status, set())
    if new_status not in allowed:
        raise InvalidStatusTransitionError(invoice.status.value, new_status.value)
    invoice.status = new_status
    if exception_reason:
        invoice.exception_reason = exception_reason
    await db.flush()
    return invoice


async def check_duplicate(db: AsyncSession, invoice_number: str, vendor_id: int) -> bool:
    """Returns True if a duplicate exists."""
    result = await db.execute(
        select(Invoice.id).where(
            Invoice.invoice_number == invoice_number,
            Invoice.vendor_id == vendor_id,
            Invoice.status != InvoiceStatus.REJECTED,
        )
    )
    return result.scalar_one_or_none() is not None


async def _check_duplicate(db: AsyncSession, invoice_number: str, vendor_id: int) -> None:
    if await check_duplicate(db, invoice_number, vendor_id):
        raise DuplicateInvoiceError(invoice_number, vendor_id)


async def validate_math(invoice: Invoice) -> list[str]:
    """Returns a list of validation errors. Empty list = valid."""
    errors: list[str] = []

    if not invoice.line_items:
        return errors

    computed_subtotal = sum(
        Decimal(str(item.amount)) for item in invoice.line_items if item.amount is not None
    )

    if invoice.subtotal is not None:
        declared = Decimal(str(invoice.subtotal))
        if abs(computed_subtotal - declared) > Decimal("0.02"):
            errors.append(
                f"Subtotal mismatch: declared={declared}, computed={computed_subtotal}"
            )

    if invoice.total_amount is not None and invoice.subtotal is not None:
        tax = Decimal(str(invoice.tax_amount or 0))
        expected_total = Decimal(str(invoice.subtotal)) + tax
        declared_total = Decimal(str(invoice.total_amount))
        if abs(expected_total - declared_total) > Decimal("0.02"):
            errors.append(
                f"Total mismatch: subtotal+tax={expected_total}, declared total={declared_total}"
            )

    return errors


async def three_way_match(
    db: AsyncSession,
    invoice: Invoice,
    tolerance_pct: float = 5.0,
) -> tuple[bool, list[str]]:
    """
    Validate invoice total against PO amount within tolerance.
    Returns (matched, list_of_discrepancies).
    """
    if not invoice.po_id or not invoice.total_amount:
        return False, ["No PO reference or invoice total missing"]

    from app.models.purchase_order import PurchaseOrder

    result = await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == invoice.po_id))
    po = result.scalar_one_or_none()
    if not po:
        return False, ["PO not found"]

    invoice_total = Decimal(str(invoice.total_amount))
    remaining = (Decimal(str(po.total_amount or 0)) - Decimal(str(po.invoiced_amount or 0)))
    tolerance = remaining * Decimal(str(tolerance_pct)) / Decimal("100")

    discrepancies = []
    if invoice_total > remaining + tolerance:
        discrepancies.append(
            f"Invoice total {invoice_total} exceeds PO remaining amount {remaining} "
            f"beyond {tolerance_pct}% tolerance"
        )

    return len(discrepancies) == 0, discrepancies
