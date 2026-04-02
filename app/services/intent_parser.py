import json
import logging
from datetime import date

from openai import AsyncOpenAI

from app.config import settings
from app.models.query import ParsedIntent

logger = logging.getLogger(__name__)

client = AsyncOpenAI(api_key=settings.openai_api_key)


def get_system_prompt() -> str:
    today = date.today().strftime("%Y/%m/%d")
    return f"""\
You are a forensic email query parser. Given a natural language query about finding emails, \
extract structured search parameters.

Today's date is {today}.

Rules:
- Dates must be in YYYY/MM/DD format. If only a month/year is given, use the 1st of that month \
for start and the last day for end.
- For relative dates like "last week", "yesterday", "past month", calculate them based on today's date.
- For person names without email addresses, put the name in the appropriate sender/receiver field.
- Extract keywords that would appear in the email subject or body.
- If the query mentions attachments, add "has:attachment" to constraints.
- If no sender/receiver distinction is clear, leave both null and put the person in keywords.
"""

PARSE_FUNCTION = {
    "name": "parse_email_query",
    "description": "Extract structured search parameters from a natural language email query",
    "parameters": {
        "type": "object",
        "properties": {
            "sender": {
                "type": ["string", "null"],
                "description": "Email sender address or name",
            },
            "receiver": {
                "type": ["string", "null"],
                "description": "Email receiver address or name",
            },
            "start_date": {
                "type": ["string", "null"],
                "description": "Start date in YYYY/MM/DD format",
            },
            "end_date": {
                "type": ["string", "null"],
                "description": "End date in YYYY/MM/DD format",
            },
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Subject/body keywords",
            },
            "subject": {
                "type": ["string", "null"],
                "description": "Specific subject line filter",
            },
            "constraints": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Additional Gmail search operators",
            },
        },
        "required": ["sender", "receiver", "start_date", "end_date", "keywords"],
    },
}


async def parse_query(query: str) -> ParsedIntent:
    """Parse a natural language email query into structured intent using OpenAI."""
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": get_system_prompt()},
            {"role": "user", "content": query},
        ],
        functions=[PARSE_FUNCTION],
        function_call={"name": "parse_email_query"},
        temperature=0,
    )

    function_call = response.choices[0].message.function_call
    if not function_call:
        raise ValueError("LLM did not return a function call response")

    parsed = json.loads(function_call.arguments)
    logger.info("Parsed intent: %s", parsed)

    return ParsedIntent(original_query=query, **parsed)


async def explain_match(query: str, email_subject: str, email_body: str) -> str:
    """Generate a brief explanation of why an email matches the query."""
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {
                "role": "system",
                "content": "You are a forensic email analyst. Briefly explain (1-2 sentences) "
                "why the given email matches the search query. Be specific about which "
                "keywords, dates, or entities matched.",
            },
            {
                "role": "user",
                "content": f"Query: {query}\nEmail Subject: {email_subject}\n"
                f"Email Body (first 500 chars): {email_body[:500]}",
            },
        ],
        temperature=0,
        max_tokens=150,
    )

    return response.choices[0].message.content or "No explanation available."
