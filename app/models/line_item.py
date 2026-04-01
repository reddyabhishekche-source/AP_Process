from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class LineItem(Base):
    __tablename__ = "line_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(Integer, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False)
    line_number: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[float | None] = mapped_column(Numeric(15, 4))
    unit_price: Mapped[float | None] = mapped_column(Numeric(15, 4))
    amount: Mapped[float | None] = mapped_column(Numeric(15, 2))
    tax_code: Mapped[str | None] = mapped_column(String(50))
    tax_amount: Mapped[float | None] = mapped_column(Numeric(15, 2))

    # GL coding
    gl_code_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("gl_codes.id", ondelete="SET NULL"))
    cost_center: Mapped[str | None] = mapped_column(String(100))
    project_code: Mapped[str | None] = mapped_column(String(100))

    # PO matching
    po_line_item_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("po_line_items.id", ondelete="SET NULL"))

    invoice: Mapped["Invoice"] = relationship("Invoice", back_populates="line_items")
    gl_code: Mapped["GLCode | None"] = relationship("GLCode", back_populates="line_items")
    po_line_item: Mapped["POLineItem | None"] = relationship("POLineItem")
