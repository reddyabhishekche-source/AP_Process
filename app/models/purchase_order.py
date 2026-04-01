import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class POStatus(str, enum.Enum):
    OPEN = "OPEN"
    PARTIALLY_INVOICED = "PARTIALLY_INVOICED"
    FULLY_INVOICED = "FULLY_INVOICED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    po_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    vendor_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"))
    company_code: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[POStatus] = mapped_column(Enum(POStatus), default=POStatus.OPEN, nullable=False)
    total_amount: Mapped[float | None] = mapped_column(Numeric(15, 2))
    invoiced_amount: Mapped[float] = mapped_column(Numeric(15, 2), default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    po_date: Mapped[date | None] = mapped_column(Date)
    # Configurable tolerance % for invoice vs PO matching
    tolerance_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=5.0, nullable=False)
    erp_po_id: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    vendor: Mapped["Vendor | None"] = relationship("Vendor", back_populates="purchase_orders")
    line_items: Mapped[list["POLineItem"]] = relationship(
        "POLineItem", back_populates="purchase_order", cascade="all, delete-orphan"
    )
    invoices: Mapped[list["Invoice"]] = relationship("Invoice", back_populates="purchase_order")


class POLineItem(Base):
    __tablename__ = "po_line_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False
    )
    line_number: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    quantity_ordered: Mapped[float | None] = mapped_column(Numeric(15, 4))
    quantity_received: Mapped[float] = mapped_column(Numeric(15, 4), default=0, nullable=False)
    quantity_invoiced: Mapped[float] = mapped_column(Numeric(15, 4), default=0, nullable=False)
    unit_price: Mapped[float | None] = mapped_column(Numeric(15, 4))
    amount: Mapped[float | None] = mapped_column(Numeric(15, 2))
    gl_code: Mapped[str | None] = mapped_column(String(50))

    purchase_order: Mapped["PurchaseOrder"] = relationship("PurchaseOrder", back_populates="line_items")
