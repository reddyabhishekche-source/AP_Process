from datetime import datetime

from pydantic import BaseModel

from app.models.approval import ApprovalStatus


class ApprovalDecision(BaseModel):
    decision: ApprovalStatus  # APPROVED or REJECTED
    comments: str | None = None


class ApprovalRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    invoice_id: int
    approver_id: int | None
    step_order: int
    status: ApprovalStatus
    comments: str | None
    decided_at: datetime | None
    due_at: datetime | None
    created_at: datetime


class ApprovalRuleCreate(BaseModel):
    name: str
    min_amount: float | None = None
    max_amount: float | None = None
    requires_po: bool | None = None
    approver_role: str
    step_order: int = 1
    company_code: str | None = None


class ApprovalRuleRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    min_amount: float | None
    max_amount: float | None
    requires_po: bool | None
    approver_role: str
    step_order: int
    is_active: bool
    company_code: str | None
    created_at: datetime
