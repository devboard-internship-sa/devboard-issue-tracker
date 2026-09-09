from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TicketLabelPayload(BaseModel):
    """Minimal label representation embedded in ticket event payloads."""

    id: str
    name: str
    color: Optional[str] = None


class FieldChangePayload(BaseModel):
    """Represents a previous vs new value diff for a single modified field."""

    old: Optional[Any] = None
    new: Optional[Any] = None


class BaseTicketPayload(BaseModel):
    """Common metadata shared across all ticket lifecycle payloads."""

    project_id: str
    project_name: Optional[str] = None
    ticket_id: str
    ticket_key: str
    ticket_title: str
    actor_id: str
    actor_name: str
    title: str
    body: str


class TicketCreatedPayload(BaseTicketPayload):
    """Payload for 'ticket.created' event."""

    ticket_type: str
    priority: str
    status: str
    story_points: Optional[int] = None
    assignee_id: Optional[str] = None
    assignee_name: Optional[str] = None
    sprint_id: Optional[str] = None
    sprint_name: Optional[str] = None
    parent_id: Optional[str] = None
    labels: List[TicketLabelPayload] = Field(default_factory=list)


class TicketUpdatedPayload(BaseTicketPayload):
    """Payload for 'ticket.updated' event (metadata edits, parent/epic changes)."""

    changes: Dict[str, FieldChangePayload] = Field(default_factory=dict)
    parent_id: Optional[str] = None
    parent_key: Optional[str] = None


class TicketDeletedPayload(BaseTicketPayload):
    """Payload for 'ticket.deleted' (soft delete) event."""

    ticket_type: str
    status: str
