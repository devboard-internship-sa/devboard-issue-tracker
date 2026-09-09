from pydantic import BaseModel


class ProjectMemberAddedPayload(BaseModel):
    """Payload specific to project.member_added event."""

    project_id: str
    project_name: str
    role: str
    inviter_id: str
    inviter_name: str
    invited_id: str
    invited_name: str
    title: str
    body: str
