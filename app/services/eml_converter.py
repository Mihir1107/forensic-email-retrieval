import io
import zipfile
from email.message import EmailMessage
from email.utils import formatdate

from app.models.query import EmailData


def email_to_eml(email_data: EmailData) -> bytes:
    """Convert an EmailData object to a standard .eml file."""
    msg = EmailMessage()

    msg["From"] = email_data.sender
    msg["To"] = email_data.receiver
    msg["Subject"] = email_data.subject
    msg["Date"] = email_data.date or formatdate(localtime=True)
    msg["Message-ID"] = email_data.message_id

    # Add any extra headers from the raw email
    for key, value in email_data.headers.items():
        if key not in ("From", "To", "Subject", "Date", "Message-ID"):
            msg[key] = value

    # Set body content — prefer HTML with text fallback
    if email_data.body_html:
        msg.set_content(email_data.body_text or "")
        msg.add_alternative(email_data.body_html, subtype="html")
    else:
        msg.set_content(email_data.body_text or "")

    # Add match explanation as a custom header if present
    if email_data.match_explanation:
        msg["X-Forensic-Match-Reason"] = email_data.match_explanation

    return msg.as_bytes()


def emails_to_zip(emails: list[EmailData]) -> bytes:
    """Convert a list of EmailData objects to a ZIP archive of .eml files."""
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, email_data in enumerate(emails):
            # Create a safe filename from subject
            safe_subject = "".join(
                c if c.isalnum() or c in " -_" else "_"
                for c in (email_data.subject or "no_subject")
            )[:60]
            filename = f"{i + 1:03d}_{safe_subject}.eml"

            eml_bytes = email_to_eml(email_data)
            zf.writestr(filename, eml_bytes)

    return buffer.getvalue()
