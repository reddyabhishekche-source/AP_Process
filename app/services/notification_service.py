"""
Notification service — sends email alerts for approval requests, exceptions, etc.
Uses SMTP. In development, mailhog captures outbound mail.
"""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings


def _send_email(to: str, subject: str, body_html: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.imap_user or "ap-noreply@example.com"
    msg["To"] = to
    msg.attach(MIMEText(body_html, "html"))

    # Fire-and-forget — log failure but don't raise
    try:
        with smtplib.SMTP("localhost", 1025) as smtp:
            smtp.sendmail(msg["From"], [to], msg.as_string())
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Failed to send notification email: %s", exc)


def notify_approver(approver_email: str, invoice_id: int, invoice_number: str | None) -> None:
    subject = f"Action Required: Invoice #{invoice_number or invoice_id} awaiting your approval"
    body = f"""
    <p>An invoice requires your approval.</p>
    <ul>
      <li><strong>Invoice ID:</strong> {invoice_id}</li>
      <li><strong>Invoice Number:</strong> {invoice_number or 'N/A'}</li>
    </ul>
    <p>Please log in to the AP Processing system to review and approve.</p>
    """
    _send_email(approver_email, subject, body)


def notify_invoice_approved(submitter_email: str, invoice_id: int) -> None:
    subject = f"Invoice #{invoice_id} has been approved"
    body = f"<p>Invoice {invoice_id} has been fully approved and will be posted to ERP.</p>"
    _send_email(submitter_email, subject, body)


def notify_invoice_exception(ap_team_email: str, invoice_id: int, reason: str) -> None:
    subject = f"Exception: Invoice #{invoice_id} requires manual review"
    body = f"""
    <p>Invoice {invoice_id} could not be automatically processed.</p>
    <p><strong>Reason:</strong> {reason}</p>
    <p>Please review it in the AP Processing system.</p>
    """
    _send_email(ap_team_email, subject, body)
