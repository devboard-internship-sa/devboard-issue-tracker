from datetime import datetime, timezone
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
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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
    created_at: datetime


class TicketUpdatedPayload(BaseTicketPayload):
    """Payload for 'ticket.updated' event (metadata edits, parent/epic changes)."""

    changes: Dict[str, FieldChangePayload] = Field(default_factory=dict)
    story_points: Optional[int] = None
    parent_id: Optional[str] = None
    parent_key: Optional[str] = None
    updated_at: datetime
    closed_at: Optional[datetime | str] = None


class TicketDeletedPayload(BaseTicketPayload):
    """Payload for 'ticket.deleted' (soft delete) event."""

    ticket_type: str
    status: str
    deleted_at: Optional[datetime] = None


class AssignedTicketItem(BaseModel):
    ticket_id: str
    ticket_key: str
    ticket_title: str
    ticket_type: Optional[str] = None
    priority: Optional[str] = None


class TicketAssignedPayload(BaseModel):
    """Payload for 'ticket.assigned' targeting single or bulk assignment notifications."""

    project_id: str
    project_name: Optional[str] = None
    actor_id: str
    actor_name: str
    assigned_to_user_id: str
    assigned_to_name: str
    assigned_to_email: Optional[str] = None
    assigned_to_discord_id: Optional[str] = None
    assigned_to_slack_id: Optional[str] = None
    tickets: List[AssignedTicketItem] = Field(default_factory=list)
    title: str
    body: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TicketItemChangePayload(BaseModel):
    ticket_id: str
    ticket_key: str
    story_points: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    closed_at: Optional[datetime | str] = None
    changes: Dict[str, FieldChangePayload]


class TicketBulkUpdatedPayload(BaseModel):
    """Payload for 'ticket.bulk_updated' event with per-ticket diff tracking."""

    project_id: str
    project_name: Optional[str] = None
    actor_id: str
    actor_name: str
    affected_count: int
    applied_updates: Dict[str, Any]
    items: List[TicketItemChangePayload]
    title: str
    body: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
