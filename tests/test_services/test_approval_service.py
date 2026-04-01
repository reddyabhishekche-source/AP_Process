import pytest

from app.models.approval import ApprovalRule, ApprovalStatus
from app.models.invoice import Invoice, InvoiceStatus, InvoiceSourceChannel
from app.models.user import User, UserRole
from app.schemas.approval import ApprovalDecision
from app.services import approval_service
from app.core.security import hash_password


@pytest.mark.asyncio
async def test_get_pending_approvals_empty(db, ap_clerk_user):
    results = await approval_service.get_pending_approvals_for_user(db, ap_clerk_user)
    assert results == []


@pytest.mark.asyncio
async def test_record_decision_approved(db):
    from app.models.approval import Approval

    # Create approver
    approver = User(
        email="approver2@test.com",
        full_name="Finance Mgr",
        hashed_password=hash_password("pass"),
        role=UserRole.FINANCE_MANAGER,
        is_active=True,
    )
    db.add(approver)

    # Create invoice
    invoice = Invoice(
        status=InvoiceStatus.PENDING_APPROVAL,
        source_channel=InvoiceSourceChannel.MANUAL_UPLOAD,
        currency="USD",
    )
    db.add(invoice)
    await db.flush()

    approval = Approval(
        invoice_id=invoice.id,
        approver_id=approver.id,
        step_order=1,
        status=ApprovalStatus.PENDING,
    )
    db.add(approval)
    await db.flush()

    decision = ApprovalDecision(decision=ApprovalStatus.APPROVED, comments="Looks good")
    updated = await approval_service.record_decision(db, approval.id, approver, decision)
    assert updated.status == ApprovalStatus.APPROVED
    assert updated.comments == "Looks good"
    assert updated.decided_at is not None


@pytest.mark.asyncio
async def test_check_all_approved_with_pending(db):
    from app.models.approval import Approval

    invoice = Invoice(
        status=InvoiceStatus.PENDING_APPROVAL,
        source_channel=InvoiceSourceChannel.MANUAL_UPLOAD,
        currency="USD",
    )
    db.add(invoice)
    await db.flush()

    approval = Approval(
        invoice_id=invoice.id,
        step_order=1,
        status=ApprovalStatus.PENDING,
    )
    db.add(approval)
    await db.flush()

    all_done = await approval_service.check_all_approved(db, invoice.id)
    assert all_done is False
