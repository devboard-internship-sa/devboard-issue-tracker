from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SprintPayload(BaseModel):
    """Shared fields for sprint lifecycle events."""

    project_id: str
    project_name: str
    sprint_id: str
    sprint_name: str
    actor_id: str
    actor_name: str
    start_date: Optional[datetime | str] = None
    end_date: Optional[datetime | str] = None
    title: str
    body: str
