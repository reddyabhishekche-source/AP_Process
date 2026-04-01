from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.invoice import InvoiceStatus
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.invoice import InvoiceCreate, InvoiceDecision, InvoiceRead, InvoiceUpdate
from app.services import invoice_service

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=PaginatedResponse[InvoiceRead])
async def list_invoices(
    status: InvoiceStatus | None = Query(None),
    vendor_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    items, total = await invoice_service.list_invoices(
        db, status=status, vendor_id=vendor_id, page=page, page_size=page_size
    )
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=InvoiceRead)
async def create_invoice(
    data: InvoiceCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await invoice_service.create_invoice(db, data)


@router.get("/{invoice_id}", response_model=InvoiceRead)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await invoice_service.get_invoice(db, invoice_id)


@router.patch("/{invoice_id}", response_model=InvoiceRead)
async def update_invoice(
    invoice_id: int,
    data: InvoiceUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await invoice_service.update_invoice(db, invoice_id, data)


@router.post("/{invoice_id}/submit", response_model=MessageResponse)
async def submit_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """AP clerk submits a reviewed invoice for approval routing."""
    await invoice_service.transition_status(db, invoice_id, InvoiceStatus.PENDING_APPROVAL)
    from app.workers.approval_workflow import route_for_approval
    route_for_approval.delay(invoice_id)
    return MessageResponse(message=f"Invoice {invoice_id} submitted for approval")


@router.post("/{invoice_id}/requeue", response_model=MessageResponse)
async def requeue_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Re-queue a failed invoice through the full pipeline."""
    from app.workers.pipeline import requeue_invoice
    requeue_invoice.delay(invoice_id)
    return MessageResponse(message=f"Invoice {invoice_id} re-queued for processing")
