from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class SprintPayload(BaseModel):
    """Shared fields for sprint lifecycle events."""

    project_id: str
    project_name: str
    sprint_id: str
    sprint_name: str
    status: str
    actor_id: str
    actor_name: str
    start_date: Optional[datetime | str] = None
    end_date: Optional[datetime | str] = None
    created_at: datetime
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    title: str
    body: str
