from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ERPSyncError
from app.models.invoice import Invoice, InvoiceStatus
from app.services.invoice_service import get_invoice, transition_status


async def sync_invoice_to_erp(db: AsyncSession, invoice_id: int) -> str:
    """
    Maps approved invoice to ERP payload and posts it.
    Returns the ERP-assigned invoice ID.
    Idempotent — safe to retry if erp_invoice_id is not yet set.
    """
    invoice = await get_invoice(db, invoice_id)

    if invoice.erp_invoice_id:
        # Already synced — return existing ID
        return invoice.erp_invoice_id

    if invoice.status != InvoiceStatus.APPROVED:
        raise ERPSyncError(f"Invoice {invoice_id} is not in APPROVED status")

    from app.integrations.erp_client import get_erp_client

    client = get_erp_client()
    payload = _build_erp_payload(invoice)

    try:
        erp_id = await client.post_invoice(payload)
    except Exception as exc:
        raise ERPSyncError(str(exc)) from exc

    invoice.erp_invoice_id = erp_id
    invoice.erp_posted_at = datetime.now(UTC)
    await transition_status(db, invoice_id, InvoiceStatus.SYNCED_TO_ERP)
    return erp_id


def _build_erp_payload(invoice: Invoice) -> dict:
    return {
        "invoice_number": invoice.invoice_number,
        "vendor_erp_code": invoice.vendor.erp_vendor_code if invoice.vendor else None,
        "invoice_date": invoice.invoice_date.isoformat() if invoice.invoice_date else None,
        "due_date": invoice.due_date.isoformat() if invoice.due_date else None,
        "currency": invoice.currency,
        "subtotal": float(invoice.subtotal or 0),
        "tax_amount": float(invoice.tax_amount or 0),
        "total_amount": float(invoice.total_amount or 0),
        "po_number": invoice.purchase_order.po_number if invoice.purchase_order else None,
        "line_items": [
            {
                "line_number": li.line_number,
                "description": li.description,
                "quantity": float(li.quantity or 0),
                "unit_price": float(li.unit_price or 0),
                "amount": float(li.amount or 0),
                "gl_code": li.gl_code.code if li.gl_code else None,
                "cost_center": li.cost_center,
            }
            for li in (invoice.line_items or [])
        ],
    }
