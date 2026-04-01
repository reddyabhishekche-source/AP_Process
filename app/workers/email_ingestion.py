"""
Email ingestion worker.
Polls the AP mailbox and creates Invoice + Document records for each attachment.
"""

import logging

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.email_ingestion.poll_email_inbox", bind=True, max_retries=3)
def poll_email_inbox(self):
    """Fetch unread invoice emails and queue each attachment for OCR processing."""
    from app.integrations.imap_client import fetch_unread_invoice_emails
    from app.integrations.s3_client import upload_file
    from app.core.database import AsyncSessionLocal
    from app.models.invoice import Invoice, InvoiceSourceChannel, InvoiceStatus
    from app.models.document import Document
    import asyncio

    emails = fetch_unread_invoice_emails()
    logger.info("Email poll: found %d emails with attachments", len(emails))

    for inv_email in emails:
        for attachment in inv_email.attachments:
            try:
                storage_key = upload_file(
                    attachment.data, attachment.filename, attachment.content_type
                )

                async def _create_records():
                    async with AsyncSessionLocal() as db:
                        doc = Document(
                            filename=attachment.filename,
                            content_type=attachment.content_type,
                            storage_key=storage_key,
                            file_size_bytes=len(attachment.data),
                            source_email_message_id=inv_email.message_id,
                        )
                        db.add(doc)
                        await db.flush()

                        invoice = Invoice(
                            status=InvoiceStatus.RECEIVED,
                            source_channel=InvoiceSourceChannel.EMAIL,
                            raw_document_id=doc.id,
                            extracted_vendor_name=None,
                        )
                        db.add(invoice)
                        await db.flush()
                        invoice_id = invoice.id
                        await db.commit()
                        return invoice_id

                invoice_id = asyncio.run(_create_records())
                logger.info("Created invoice %d from email attachment %s", invoice_id, attachment.filename)

                # Kick off OCR pipeline
                process_document.delay(invoice_id)

            except Exception as exc:
                logger.error("Failed to process attachment %s: %s", attachment.filename, exc)


@celery_app.task(name="app.workers.email_ingestion.process_document", bind=True, max_retries=3)
def process_document(self, invoice_id: int):
    """Entry point alias — delegates to OCR worker."""
    from app.workers.ocr_processing import run_ocr
    run_ocr.delay(invoice_id)
