from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Receipt(Base):
    """Goods Receipt / Delivery Receipt Note (DRN)."""

    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    po_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("purchase_orders.id", ondelete="SET NULL"))
    vendor_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendors.id", ondelete="SET NULL"))
    receipt_number: Mapped[str | None] = mapped_column(String(100), index=True)
    received_date: Mapped[date | None] = mapped_column(Date)
    received_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    document_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("documents.id", ondelete="SET NULL"))
    location: Mapped[str | None] = mapped_column(String(255))
    erp_receipt_id: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    purchase_order: Mapped["PurchaseOrder | None"] = relationship("PurchaseOrder")
    vendor: Mapped["Vendor | None"] = relationship("Vendor")
    received_by: Mapped["User | None"] = relationship("User")
    document: Mapped["Document | None"] = relationship("Document")
    line_items: Mapped[list["ReceiptLineItem"]] = relationship(
        "ReceiptLineItem", back_populates="receipt", cascade="all, delete-orphan"
    )


class ReceiptLineItem(Base):
    __tablename__ = "receipt_line_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False
    )
    po_line_item_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("po_line_items.id", ondelete="SET NULL")
    )
    description: Mapped[str | None] = mapped_column(Text)
    quantity_received: Mapped[float | None] = mapped_column(Numeric(15, 4))
    unit_price: Mapped[float | None] = mapped_column(Numeric(15, 4))
    amount: Mapped[float | None] = mapped_column(Numeric(15, 2))

    receipt: Mapped["Receipt"] = relationship("Receipt", back_populates="line_items")
    po_line_item: Mapped["POLineItem | None"] = relationship("POLineItem")
