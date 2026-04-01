"""
Approval workflow worker.
Routes invoices to approvers, handles escalation.
"""

import asyncio
import logging

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.approval_workflow.route_for_approval", bind=True, max_retries=3)
def route_for_approval(self, invoice_id: int):
    try:
        asyncio.run(_route_async(invoice_id))
    except Exception as exc:
        logger.error("Approval routing failed for invoice %d: %s", invoice_id, exc)
        raise self.retry(exc=exc)


async def _route_async(invoice_id: int):
    from app.core.database import AsyncSessionLocal
    from app.services.approval_service import route_invoice_for_approval
    from app.services.invoice_service import get_invoice
    from app.services.notification_service import notify_approver

    async with AsyncSessionLocal() as db:
        invoice = await get_invoice(db, invoice_id)
        approvals = await route_invoice_for_approval(db, invoice)
        await db.commit()

        for approval in approvals:
            if approval.approver_id:
                # Notify assigned approver
                from app.models.user import User
                from sqlalchemy import select
                result = await db.execute(select(User).where(User.id == approval.approver_id))
                approver = result.scalar_one_or_none()
                if approver and approver.email:
                    notify_approver(approver.email, invoice_id, invoice.invoice_number)

        if not approvals:
            # Auto-approved (no rule matched)
            from app.models.invoice import InvoiceStatus
            from app.services.invoice_service import transition_status
            await transition_status(db, invoice_id, InvoiceStatus.APPROVED)
            await db.commit()
            logger.info("Invoice %d auto-approved (no rule matched)", invoice_id)
            from app.workers.erp_sync import sync_to_erp
            sync_to_erp.delay(invoice_id)


@celery_app.task(name="app.workers.approval_workflow.escalate_overdue_approvals")
def escalate_overdue_approvals():
    asyncio.run(_escalate_async())


async def _escalate_async():
    from app.core.database import AsyncSessionLocal
    from app.services.approval_service import escalate_overdue_approvals as svc_escalate

    async with AsyncSessionLocal() as db:
        count = await svc_escalate(db)
        await db.commit()
        if count:
            logger.warning("Escalated %d overdue approvals", count)


@celery_app.task(name="app.workers.approval_workflow.on_approval_decision")
def on_approval_decision(invoice_id: int):
    """Called after an approval decision is recorded via the API."""
    asyncio.run(_check_completion_async(invoice_id))


async def _check_completion_async(invoice_id: int):
    from app.core.database import AsyncSessionLocal
    from app.models.approval import ApprovalStatus
    from app.models.invoice import InvoiceStatus
    from app.services.approval_service import check_all_approved
    from app.services.invoice_service import get_invoice, transition_status
    from sqlalchemy import select
    from app.models.approval import Approval

    async with AsyncSessionLocal() as db:
        # Check if any step was rejected
        result = await db.execute(
            select(Approval).where(
                Approval.invoice_id == invoice_id,
                Approval.status == ApprovalStatus.REJECTED,
            )
        )
        if result.scalar_one_or_none():
            await transition_status(db, invoice_id, InvoiceStatus.REJECTED)
            await db.commit()
            return

        all_done = await check_all_approved(db, invoice_id)
        if all_done:
            await transition_status(db, invoice_id, InvoiceStatus.APPROVED)
            await db.commit()
            logger.info("Invoice %d fully approved — queuing ERP sync", invoice_id)
            from app.workers.erp_sync import sync_to_erp
            sync_to_erp.delay(invoice_id)
