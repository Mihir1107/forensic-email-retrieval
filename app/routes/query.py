import asyncio
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.query import ParsedIntent, QueryRequest
from app.services.eml_converter import emails_to_zip
from app.services.intent_parser import explain_match, parse_query
from app.services.n8n_client import trigger_email_retrieval

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/query")
async def query_emails(request: QueryRequest):
    """
    Accept a natural language email query, parse it, retrieve matching emails
    via n8n/Gmail, and return them as a downloadable ZIP of .eml files.
    """
    # Step 1: Parse natural language → structured intent
    try:
        intent: ParsedIntent = await parse_query(request.query)
    except Exception as e:
        logger.error("Intent parsing failed: %s", e)
        raise HTTPException(status_code=422, detail=f"Failed to parse query: {e}")

    # Step 2: Trigger n8n workflow to retrieve emails
    try:
        emails = await trigger_email_retrieval(intent)
    except Exception as e:
        logger.error("n8n retrieval failed: %s", e)
        raise HTTPException(status_code=502, detail=f"Email retrieval failed: {e}")

    if not emails:
        raise HTTPException(status_code=404, detail="No emails matched the query")

    # Step 3: Optional enrichment — explain why each email matched
    if request.enrichment:
        async def enrich(email_data):
            email_data.match_explanation = await explain_match(
                request.query, email_data.subject, email_data.body_text
            )
            return email_data

        emails = await asyncio.gather(*[enrich(e) for e in emails])

    # Step 4: Convert to .eml files and package as ZIP
    zip_bytes = emails_to_zip(emails)

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=forensic_emails.zip"},
    )


@router.post("/query/preview")
async def preview_emails(request: QueryRequest):
    """Parse query, retrieve emails, return JSON (for frontend preview)."""
    try:
        intent = await parse_query(request.query)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to parse query: {e}")

    try:
        emails = await trigger_email_retrieval(intent)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Email retrieval failed: {e}")

    if not emails:
        raise HTTPException(status_code=404, detail="No emails matched the query")

    if request.enrichment:
        async def enrich(email_data):
            email_data.match_explanation = await explain_match(
                request.query, email_data.subject, email_data.body_text
            )
            return email_data
        emails = await asyncio.gather(*[enrich(e) for e in emails])

    return {
        "intent": intent.model_dump(exclude_none=True),
        "emails": [e.model_dump(exclude_none=True) for e in emails],
        "count": len(emails),
    }


@router.post("/query/parse")
async def parse_only(request: QueryRequest):
    """Parse a query and return the structured intent without retrieving emails.
    Useful for debugging and previewing what the LLM extracted."""
    try:
        intent = await parse_query(request.query)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to parse query: {e}")

    return intent.model_dump(exclude_none=True)
