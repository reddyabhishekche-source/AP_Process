import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class InvoiceStatus(str, enum.Enum):
    RECEIVED = "RECEIVED"
    OCR_PROCESSING = "OCR_PROCESSING"
    PENDING_MATCH = "PENDING_MATCH"
    PENDING_VALIDATION = "PENDING_VALIDATION"
    PENDING_REVIEW = "PENDING_REVIEW"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SYNCED_TO_ERP = "SYNCED_TO_ERP"
    ERROR = "ERROR"


class InvoiceSourceChannel(str, enum.Enum):
    EMAIL = "EMAIL"
    MANUAL_UPLOAD = "MANUAL_UPLOAD"
    API = "API"


# Valid status transitions — state machine
VALID_TRANSITIONS: dict[InvoiceStatus, set[InvoiceStatus]] = {
    InvoiceStatus.RECEIVED: {InvoiceStatus.OCR_PROCESSING, InvoiceStatus.ERROR},
    InvoiceStatus.OCR_PROCESSING: {InvoiceStatus.PENDING_MATCH, InvoiceStatus.PENDING_REVIEW, InvoiceStatus.ERROR},
    InvoiceStatus.PENDING_MATCH: {InvoiceStatus.PENDING_VALIDATION, InvoiceStatus.PENDING_REVIEW, InvoiceStatus.ERROR},
    InvoiceStatus.PENDING_VALIDATION: {
        InvoiceStatus.PENDING_REVIEW,
        InvoiceStatus.PENDING_APPROVAL,
        InvoiceStatus.ERROR,
    },
    InvoiceStatus.PENDING_REVIEW: {InvoiceStatus.PENDING_APPROVAL, InvoiceStatus.REJECTED},
    InvoiceStatus.PENDING_APPROVAL: {InvoiceStatus.APPROVED, InvoiceStatus.REJECTED},
    InvoiceStatus.APPROVED: {InvoiceStatus.SYNCED_TO_ERP},
    InvoiceStatus.REJECTED: set(),
    InvoiceStatus.SYNCED_TO_ERP: set(),
    InvoiceStatus.ERROR: {InvoiceStatus.RECEIVED},  # allow re-queue
}


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), index=True)
    vendor_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"), index=True)
    raw_document_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("documents.id", ondelete="SET NULL"), unique=True
    )
    po_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("purchase_orders.id", ondelete="SET NULL"))

    status: Mapped[InvoiceStatus] = mapped_column(
        Enum(InvoiceStatus), default=InvoiceStatus.RECEIVED, nullable=False, index=True
    )
    source_channel: Mapped[InvoiceSourceChannel] = mapped_column(
        Enum(InvoiceSourceChannel), default=InvoiceSourceChannel.EMAIL, nullable=False
    )

    invoice_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    subtotal: Mapped[float | None] = mapped_column(Numeric(15, 2))
    tax_amount: Mapped[float | None] = mapped_column(Numeric(15, 2))
    total_amount: Mapped[float | None] = mapped_column(Numeric(15, 2))

    # Extracted from document — may differ from matched vendor
    extracted_vendor_name: Mapped[str | None] = mapped_column(String(255))
    extracted_vendor_tax_id: Mapped[str | None] = mapped_column(String(50))

    # Confidence scores from AI
    extraction_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    match_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))

    # Exception tracking
    exception_reason: Mapped[str | None] = mapped_column(Text)

    # ERP posting
    erp_invoice_id: Mapped[str | None] = mapped_column(String(100))
    erp_posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    vendor: Mapped["Vendor | None"] = relationship("Vendor", back_populates="invoices")
    raw_document: Mapped["Document | None"] = relationship("Document", back_populates="invoice")
    purchase_order: Mapped["PurchaseOrder | None"] = relationship("PurchaseOrder", back_populates="invoices")
    line_items: Mapped[list["LineItem"]] = relationship(
        "LineItem", back_populates="invoice", cascade="all, delete-orphan"
    )
    approvals: Mapped[list["Approval"]] = relationship(
        "Approval", back_populates="invoice", cascade="all, delete-orphan"
    )
