from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_role
from app.models.invoice import Invoice, InvoiceStatus
from app.models.user import UserRole
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post(
    "/pipeline/trigger/{invoice_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.AP_CLERK))],
)
async def trigger_pipeline(invoice_id: int):
    """Manually trigger the processing pipeline for an invoice."""
    from app.workers.pipeline import process_invoice_pipeline
    process_invoice_pipeline.delay(invoice_id)
    return MessageResponse(message=f"Pipeline triggered for invoice {invoice_id}")


@router.post(
    "/erp/sync/{invoice_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)
async def trigger_erp_sync(invoice_id: int):
    from app.workers.erp_sync import sync_to_erp
    sync_to_erp.delay(invoice_id)
    return MessageResponse(message=f"ERP sync triggered for invoice {invoice_id}")


@router.get(
    "/dashboard/stats",
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.FINANCE_MANAGER, UserRole.AP_CLERK))],
)
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Return invoice counts by status for the dashboard."""
    result = await db.execute(
        select(Invoice.status, func.count(Invoice.id).label("count"))
        .group_by(Invoice.status)
    )
    rows = result.all()
    return {row.status.value: row.count for row in rows}


@router.post(
    "/erp/sync-all-masters",
    response_model=MessageResponse,
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)
async def sync_erp_masters():
    """Trigger a full ERP master data sync (vendors, POs)."""
    # In production this would queue a Celery task to pull from ERP
    return MessageResponse(message="ERP master data sync queued")
