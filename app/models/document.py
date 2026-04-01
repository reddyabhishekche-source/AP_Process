from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer)
    # Raw OCR text output
    ocr_text: Mapped[str | None] = mapped_column(Text)
    # JSON extraction payload from AI
    extraction_payload: Mapped[str | None] = mapped_column(Text)
    source_email_message_id: Mapped[str | None] = mapped_column(String(500))
    uploaded_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    uploaded_by_user: Mapped["User | None"] = relationship("User", back_populates="uploaded_documents")
    invoice: Mapped["Invoice | None"] = relationship("Invoice", back_populates="raw_document")
