from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.integrations.s3_client import download_file, upload_file
from app.models.invoice import Invoice, InvoiceSourceChannel, InvoiceStatus
from app.models.user import User
from app.schemas.document import DocumentRead, DocumentUploadResponse
from app.services.document_service import create_document, get_document

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

    data = await file.read()
    if len(data) > 50 * 1024 * 1024:  # 50 MB limit
        raise HTTPException(status_code=413, detail="File too large (max 50 MB)")

    storage_key = upload_file(data, file.filename, file.content_type)
    doc = await create_document(
        db,
        filename=file.filename,
        content_type=file.content_type,
        storage_key=storage_key,
        file_size_bytes=len(data),
        uploaded_by=current_user.id,
    )

    # Create a stub invoice record
    invoice = Invoice(
        status=InvoiceStatus.RECEIVED,
        source_channel=InvoiceSourceChannel.MANUAL_UPLOAD,
        raw_document_id=doc.id,
    )
    db.add(invoice)
    await db.flush()

    # Kick off processing pipeline
    from app.workers.pipeline import process_invoice_pipeline
    process_invoice_pipeline.delay(invoice.id)

    return DocumentUploadResponse(
        document_id=doc.id,
        filename=doc.filename,
        storage_key=doc.storage_key,
        invoice_id=invoice.id,
    )


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document_meta(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await get_document(db, document_id)


@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = await get_document(db, document_id)
    file_bytes = download_file(doc.storage_key)

    return StreamingResponse(
        iter([file_bytes]),
        media_type=doc.content_type,
        headers={"Content-Disposition": f'attachment; filename="{doc.filename}"'},
    )
