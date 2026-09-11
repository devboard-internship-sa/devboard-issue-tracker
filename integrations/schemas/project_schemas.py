from datetime import datetime, timezone

from pydantic import BaseModel, Field


class ProjectMemberAddedPayload(BaseModel):
    """Payload specific to project.member_added event."""

    project_id: str
    project_name: str
    role: str
    inviter_id: str
    inviter_name: str
    invited_id: str
    invited_name: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    title: str
    body: str
