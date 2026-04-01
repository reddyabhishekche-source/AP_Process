from datetime import date, datetime

from pydantic import BaseModel


class ReceiptLineItemCreate(BaseModel):
    po_line_item_id: int | None = None
    description: str | None = None
    quantity_received: float | None = None
    unit_price: float | None = None
    amount: float | None = None


class ReceiptLineItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    po_line_item_id: int | None
    description: str | None
    quantity_received: float | None
    unit_price: float | None
    amount: float | None


class ReceiptCreate(BaseModel):
    po_id: int | None = None
    vendor_id: int | None = None
    receipt_number: str | None = None
    received_date: date | None = None
    location: str | None = None
    document_id: int | None = None
    line_items: list[ReceiptLineItemCreate] = []


class ReceiptUpdate(BaseModel):
    receipt_number: str | None = None
    received_date: date | None = None
    location: str | None = None


class ReceiptRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    po_id: int | None
    vendor_id: int | None
    receipt_number: str | None
    received_date: date | None
    received_by_id: int | None
    document_id: int | None
    location: str | None
    erp_receipt_id: str | None
    created_at: datetime
    line_items: list[ReceiptLineItemRead] = []
