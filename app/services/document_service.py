from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.document import Document
from sqlalchemy import select


async def create_document(
    db: AsyncSession,
    filename: str,
    content_type: str,
    storage_key: str,
    file_size_bytes: int | None = None,
    uploaded_by: int | None = None,
    source_email_message_id: str | None = None,
) -> Document:
    doc = Document(
        filename=filename,
        content_type=content_type,
        storage_key=storage_key,
        file_size_bytes=file_size_bytes,
        uploaded_by=uploaded_by,
        source_email_message_id=source_email_message_id,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)
    return doc


async def get_document(db: AsyncSession, document_id: int) -> Document:
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", document_id)
    return doc


async def update_ocr_result(
    db: AsyncSession,
    document_id: int,
    ocr_text: str,
    extraction_payload: str,
) -> Document:
    doc = await get_document(db, document_id)
    doc.ocr_text = ocr_text
    doc.extraction_payload = extraction_payload
    await db.flush()
    return doc
