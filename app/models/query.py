from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Raw natural language query from the user."""
    query: str = Field(..., description="Natural language email search query")
    enrichment: bool = Field(
        default=False,
        description="Whether to include AI explanation of why each email matched",
    )


class ParsedIntent(BaseModel):
    """Structured parameters extracted from the natural language query."""
    sender: str | None = Field(default=None, description="Email sender address or name")
    receiver: str | None = Field(default=None, description="Email receiver address or name")
    start_date: str | None = Field(default=None, description="Start date in YYYY/MM/DD format")
    end_date: str | None = Field(default=None, description="End date in YYYY/MM/DD format")
    keywords: list[str] = Field(default_factory=list, description="Subject/body keywords to search for")
    subject: str | None = Field(default=None, description="Specific subject line filter")
    constraints: list[str] = Field(
        default_factory=list,
        description="Additional search constraints (e.g., has:attachment, label:important)",
    )
    original_query: str = Field(..., description="The original natural language query")


class EmailData(BaseModel):
    """A single email returned from n8n/Gmail."""
    message_id: str
    subject: str = ""
    sender: str = ""
    receiver: str = ""
    date: str = ""
    body_text: str = ""
    body_html: str = ""
    headers: dict[str, str] = Field(default_factory=dict)
    match_explanation: str | None = None
