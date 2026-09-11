from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class LabelPayload(BaseModel):
    """Payload specific to label.added and label.removed events."""

    project_id: str
    ticket_id: str
    ticket_key: str
    ticket_title: str
    label_id: str
    label_name: str
    label_color: Optional[str] = None
    actor_id: str
    actor_name: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    title: str
    body: str
