import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CommentMentionPayload(BaseModel):
    """Payload specific to comment.mentioned event."""

    ticket_id: str
    ticket_key: str
    ticket_title: str
    comment_id: str
    comment_content: str
    author_id: str
    author_name: str
    title: str
    body: str


class IntegrationEventEnvelope(BaseModel):
    """Envelope required for all events pushed to the integrations microservice."""

    event_type: str
    payload: Dict[str, Any]
    project_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    recipient_ids: List[uuid.UUID] = Field(default_factory=list)
    source: str = "core"
