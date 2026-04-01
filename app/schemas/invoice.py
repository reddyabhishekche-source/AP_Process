from datetime import date, datetime

from pydantic import BaseModel

from app.models.invoice import InvoiceSourceChannel, InvoiceStatus


class LineItemCreate(BaseModel):
    line_number: int | None = None
    description: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    amount: float | None = None
    tax_code: str | None = None
    tax_amount: float | None = None
    gl_code_id: int | None = None
    cost_center: str | None = None
    project_code: str | None = None
    po_line_item_id: int | None = None


class LineItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    line_number: int | None
    description: str | None
    quantity: float | None
    unit_price: float | None
    amount: float | None
    tax_code: str | None
    tax_amount: float | None
    gl_code_id: int | None
    cost_center: str | None
    project_code: str | None
    po_line_item_id: int | None


class InvoiceCreate(BaseModel):
    invoice_number: str | None = None
    vendor_id: int | None = None
    po_id: int | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str = "USD"
    subtotal: float | None = None
    tax_amount: float | None = None
    total_amount: float | None = None
    source_channel: InvoiceSourceChannel = InvoiceSourceChannel.MANUAL_UPLOAD
    line_items: list[LineItemCreate] = []


class InvoiceUpdate(BaseModel):
    invoice_number: str | None = None
    vendor_id: int | None = None
    po_id: int | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = None
    subtotal: float | None = None
    tax_amount: float | None = None
    total_amount: float | None = None
    exception_reason: str | None = None


class InvoiceRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    invoice_number: str | None
    vendor_id: int | None
    raw_document_id: int | None
    po_id: int | None
    status: InvoiceStatus
    source_channel: InvoiceSourceChannel
    invoice_date: date | None
    due_date: date | None
    currency: str
    subtotal: float | None
    tax_amount: float | None
    total_amount: float | None
    extracted_vendor_name: str | None
    extraction_confidence: float | None
    match_confidence: float | None
    exception_reason: str | None
    erp_invoice_id: str | None
    erp_posted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    line_items: list[LineItemRead] = []


class InvoiceDecision(BaseModel):
    comments: str | None = None


class InvoiceListFilter(BaseModel):
    status: InvoiceStatus | None = None
    vendor_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    page: int = 1
    page_size: int = 20
