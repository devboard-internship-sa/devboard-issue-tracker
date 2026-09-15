import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IntegrationEventEnvelope(BaseModel):
    """Envelope required for all events pushed to the integrations microservice."""

    event_type: str
    payload: Dict[str, Any]
    team_id: Optional[uuid.UUID] = None
    project_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    recipient_ids: List[uuid.UUID] = Field(default_factory=list)
    source: str = "core"
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
