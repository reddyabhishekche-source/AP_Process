from datetime import datetime

from pydantic import BaseModel


class DocumentRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    filename: str
    content_type: str
    file_size_bytes: int | None
    source_email_message_id: str | None
    uploaded_by: int | None
    created_at: datetime


class DocumentUploadResponse(BaseModel):
    document_id: int
    filename: str
    storage_key: str
    invoice_id: int | None = None
