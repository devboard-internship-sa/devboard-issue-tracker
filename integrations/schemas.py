import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EventType(StrEnum):
    # --- SPRINT ---
    SPRINT_STARTED = "sprint.started"
    SPRINT_COMPLETED = "sprint.completed"
    SPRINT_CREATED = "sprint.created"
    SPRINT_DELETED = "sprint.deleted"

    # --- TICKET ---
    TICKET_ASSIGNED = "ticket.assigned"

    # --- COMMENT ---
    COMMENT_MENTIONED = "comment.mentioned"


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


class SprintPayload(BaseModel):
    """Shared fields for sprint lifecycle events."""

    project_id: str
    project_name: str
    sprint_id: str
    sprint_name: str
    start_date: Optional[datetime | str] = None
    end_date: Optional[datetime | str] = None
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
