import logging
from datetime import datetime, timezone

import httpx

from app.config import settings
from app.models.query import EmailData, ParsedIntent

logger = logging.getLogger(__name__)


def build_gmail_query(intent: ParsedIntent) -> str:
    """Build a Gmail search query string from parsed intent."""
    parts = []
    if intent.sender:
        parts.append(f"from:{intent.sender}")
    if intent.receiver:
        parts.append(f"to:{intent.receiver}")
    if intent.start_date:
        parts.append(f"after:{intent.start_date}")
    if intent.end_date:
        parts.append(f"before:{intent.end_date}")
    if intent.subject:
        parts.append(f"subject:{intent.subject}")
    if intent.keywords:
        parts.append(" OR ".join(intent.keywords))
    if intent.constraints:
        parts.extend(intent.constraints)
    query = " ".join(parts)
    logger.info("Built Gmail query: %s", query)
    return query


async def trigger_email_retrieval(intent: ParsedIntent) -> list[EmailData]:
    """Send parsed intent to n8n webhook and return retrieved emails."""
    gmail_query = build_gmail_query(intent)
    payload = {
        **intent.model_dump(exclude_none=True),
        "gmail_query": gmail_query,
    }

    headers = {"Content-Type": "application/json"}
    if settings.n8n_webhook_secret:
        headers["X-Webhook-Secret"] = settings.n8n_webhook_secret

    async with httpx.AsyncClient(timeout=settings.n8n_timeout_seconds) as client:
        logger.info("Triggering n8n webhook at %s", settings.n8n_webhook_url)
        response = await client.post(
            settings.n8n_webhook_url,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()

    data = response.json()

    # n8n returns either a list of emails or a wrapper object
    email_list = data if isinstance(data, list) else data.get("emails", [])

    if email_list:
        logger.info("First email raw keys: %s", list(email_list[0].keys()))
        logger.info("First email raw data: %s", {k: str(v)[:100] for k, v in email_list[0].items()})

    emails = []
    for item in email_list:
        # Handle _raw_keys debug field
        raw_keys = item.get("_raw_keys", "")
        if raw_keys:
            logger.info("n8n raw Gmail keys: %s", raw_keys)

        sender = item.get("from", item.get("sender", item.get("From", "")))
        receiver = item.get("to", item.get("receiver", item.get("To", "")))

        # Handle case where from/to might be objects
        if isinstance(sender, dict):
            sender = sender.get("emailAddress", sender.get("text", str(sender)))
        if isinstance(receiver, dict):
            receiver = receiver.get("emailAddress", receiver.get("text", str(receiver)))

        # Convert internalDate (ms timestamp) to readable date
        date_val = item.get("date", item.get("Date", item.get("internalDate", "")))
        if date_val and str(date_val).isdigit():
            ts = int(date_val) / 1000  # ms to seconds
            date_val = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S %z")

        emails.append(
            EmailData(
                message_id=item.get("message_id", item.get("id", item.get("messageId", ""))),
                subject=item.get("subject", item.get("Subject", "")),
                sender=str(sender),
                receiver=str(receiver),
                date=str(date_val),
                body_text=item.get("body_text", item.get("textPlainBody", item.get("snippet", ""))),
                body_html=item.get("body_html", item.get("textHtmlBody", "")),
                headers=item.get("headers", {}),
            )
        )

    logger.info("Retrieved %d emails from n8n", len(emails))
    return emails
