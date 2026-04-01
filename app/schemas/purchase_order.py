from datetime import date, datetime

from pydantic import BaseModel

from app.models.purchase_order import POStatus


class POLineItemCreate(BaseModel):
    line_number: int | None = None
    description: str | None = None
    quantity_ordered: float | None = None
    unit_price: float | None = None
    amount: float | None = None
    gl_code: str | None = None


class POLineItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    line_number: int | None
    description: str | None
    quantity_ordered: float | None
    quantity_received: float
    quantity_invoiced: float
    unit_price: float | None
    amount: float | None
    gl_code: str | None


class PurchaseOrderCreate(BaseModel):
    po_number: str
    vendor_id: int | None = None
    company_code: str | None = None
    total_amount: float | None = None
    currency: str = "USD"
    po_date: date | None = None
    tolerance_pct: float = 5.0
    line_items: list[POLineItemCreate] = []


class PurchaseOrderUpdate(BaseModel):
    vendor_id: int | None = None
    status: POStatus | None = None
    total_amount: float | None = None
    tolerance_pct: float | None = None


class PurchaseOrderRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    po_number: str
    vendor_id: int | None
    company_code: str | None
    status: POStatus
    total_amount: float | None
    invoiced_amount: float
    currency: str
    po_date: date | None
    tolerance_pct: float
    erp_po_id: str | None
    created_at: datetime
    line_items: list[POLineItemRead] = []
