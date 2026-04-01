"""
IMAP client for fetching invoice emails from the AP mailbox.
"""

import email
import imaplib
import logging
from dataclasses import dataclass, field

from app.core.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/tiff",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
}


@dataclass
class EmailAttachment:
    filename: str
    content_type: str
    data: bytes


@dataclass
class InvoiceEmail:
    message_id: str
    subject: str
    sender: str
    attachments: list[EmailAttachment] = field(default_factory=list)


def fetch_unread_invoice_emails() -> list[InvoiceEmail]:
    """Connect to IMAP inbox and return unread emails with supported attachments."""
    if not settings.imap_host or not settings.imap_user:
        logger.warning("IMAP not configured — skipping email ingestion")
        return []

    results: list[InvoiceEmail] = []
    try:
        conn = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
        conn.login(settings.imap_user, settings.imap_password)
        conn.select(settings.imap_mailbox)

        _, message_ids = conn.search(None, "UNSEEN")
        for msg_id in message_ids[0].split():
            _, msg_data = conn.fetch(msg_id, "(RFC822)")
            raw = msg_data[0][1]
            parsed = email.message_from_bytes(raw)

            invoice_email = InvoiceEmail(
                message_id=parsed.get("Message-ID", msg_id.decode()),
                subject=parsed.get("Subject", ""),
                sender=parsed.get("From", ""),
            )

            for part in parsed.walk():
                ct = part.get_content_type()
                disposition = part.get("Content-Disposition", "")
                if "attachment" in disposition or ct in SUPPORTED_CONTENT_TYPES:
                    filename = part.get_filename() or f"attachment.{ct.split('/')[-1]}"
                    data = part.get_payload(decode=True)
                    if data:
                        invoice_email.attachments.append(
                            EmailAttachment(filename=filename, content_type=ct, data=data)
                        )

            if invoice_email.attachments:
                results.append(invoice_email)
                # Mark as read
                conn.store(msg_id, "+FLAGS", "\\Seen")

        conn.logout()
    except Exception as exc:
        logger.error("IMAP fetch failed: %s", exc)

    return results
