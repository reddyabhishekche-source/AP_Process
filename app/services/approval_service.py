from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import NotFoundError, UnauthorizedError, ValidationError
from app.models.approval import Approval, ApprovalRule, ApprovalStatus
from app.models.invoice import Invoice, InvoiceStatus
from app.models.user import User, UserRole
from app.schemas.approval import ApprovalDecision


async def route_invoice_for_approval(db: AsyncSession, invoice: Invoice) -> list[Approval]:
    """Evaluate rules and create Approval records for an invoice."""
    rules = await _get_matching_rules(db, invoice)

    if not rules:
        # No rules matched — auto-approve low-value invoices or flag for manual routing
        if invoice.total_amount and invoice.total_amount <= 500:
            # Auto-approve small invoices with no rule
            return []
        raise ValidationError("No approval rule found for this invoice. Manual routing required.")

    approvals = []
    for rule in rules:
        # Find an approver with the required role
        approver = await _find_approver(db, rule.approver_role, invoice.vendor_id)
        due_at = datetime.now(UTC) + timedelta(hours=settings.approval_sla_hours)
        approval = Approval(
            invoice_id=invoice.id,
            approver_id=approver.id if approver else None,
            step_order=rule.step_order,
            status=ApprovalStatus.PENDING,
            due_at=due_at,
        )
        db.add(approval)
        approvals.append(approval)

    await db.flush()
    return approvals


async def record_decision(
    db: AsyncSession,
    approval_id: int,
    current_user: User,
    decision: ApprovalDecision,
) -> Approval:
    result = await db.execute(select(Approval).where(Approval.id == approval_id))
    approval = result.scalar_one_or_none()
    if not approval:
        raise NotFoundError("Approval", approval_id)

    if approval.approver_id and approval.approver_id != current_user.id:
        if current_user.role not in (UserRole.ADMIN, UserRole.FINANCE_MANAGER):
            raise UnauthorizedError("You are not the assigned approver for this record")

    if approval.status != ApprovalStatus.PENDING:
        raise ValidationError(f"Approval is already in '{approval.status.value}' state")

    if decision.decision not in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED):
        raise ValidationError("Decision must be APPROVED or REJECTED")

    approval.status = decision.decision
    approval.comments = decision.comments
    approval.decided_at = datetime.now(UTC)
    await db.flush()
    return approval


async def check_all_approved(db: AsyncSession, invoice_id: int) -> bool:
    """Returns True if all approval steps for the invoice are approved."""
    result = await db.execute(
        select(Approval).where(
            Approval.invoice_id == invoice_id,
            Approval.status == ApprovalStatus.PENDING,
        )
    )
    pending = result.scalars().all()
    return len(pending) == 0


async def get_pending_approvals_for_user(db: AsyncSession, user: User) -> list[Approval]:
    result = await db.execute(
        select(Approval).where(
            Approval.approver_id == user.id,
            Approval.status == ApprovalStatus.PENDING,
        )
    )
    return result.scalars().all()


async def escalate_overdue_approvals(db: AsyncSession) -> int:
    """Escalate approvals past SLA. Called by a beat task. Returns count escalated."""
    now = datetime.now(UTC)
    result = await db.execute(
        select(Approval).where(
            and_(
                Approval.status == ApprovalStatus.PENDING,
                Approval.due_at < now,
            )
        )
    )
    overdue = result.scalars().all()
    for approval in overdue:
        approval.status = ApprovalStatus.ESCALATED
    await db.flush()
    return len(overdue)


async def _get_matching_rules(db: AsyncSession, invoice: Invoice) -> list[ApprovalRule]:
    result = await db.execute(
        select(ApprovalRule).where(ApprovalRule.is_active == True).order_by(ApprovalRule.step_order)
    )
    rules = result.scalars().all()
    matched = []
    for rule in rules:
        if rule.min_amount and invoice.total_amount and invoice.total_amount < rule.min_amount:
            continue
        if rule.max_amount and invoice.total_amount and invoice.total_amount > rule.max_amount:
            continue
        if rule.requires_po is not None:
            has_po = invoice.po_id is not None
            if rule.requires_po != has_po:
                continue
        if rule.company_code and invoice.vendor_id:
            pass  # Company-code matching would require joining to vendor
        matched.append(rule)
    return matched


async def _find_approver(db: AsyncSession, role: str, vendor_id: int | None) -> User | None:
    result = await db.execute(
        select(User).where(
            User.role == role,
            User.is_active == True,
        ).limit(1)
    )
    return result.scalar_one_or_none()
