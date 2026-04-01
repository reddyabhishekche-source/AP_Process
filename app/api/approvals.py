from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.approval import ApprovalRule
from app.models.user import User, UserRole
from app.schemas.approval import ApprovalDecision, ApprovalRead, ApprovalRuleCreate, ApprovalRuleRead
from app.services import approval_service

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/pending", response_model=list[ApprovalRead])
async def get_pending_approvals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await approval_service.get_pending_approvals_for_user(db, current_user)


@router.post("/{approval_id}/decide", response_model=ApprovalRead)
async def decide_approval(
    approval_id: int,
    data: ApprovalDecision,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    approval = await approval_service.record_decision(db, approval_id, current_user, data)
    # Trigger downstream check asynchronously
    from app.workers.approval_workflow import on_approval_decision
    on_approval_decision.delay(approval.invoice_id)
    return approval


# Approval rules management (admin only)
@router.get("/rules", response_model=list[ApprovalRuleRead], dependencies=[Depends(require_role(UserRole.ADMIN))])
async def list_rules(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ApprovalRule).order_by(ApprovalRule.step_order))
    return result.scalars().all()


@router.post("/rules", response_model=ApprovalRuleRead, dependencies=[Depends(require_role(UserRole.ADMIN))])
async def create_rule(data: ApprovalRuleCreate, db: AsyncSession = Depends(get_db)):
    rule = ApprovalRule(**data.model_dump())
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    return rule
