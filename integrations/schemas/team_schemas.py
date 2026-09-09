from pydantic import BaseModel


class TeamMemberAddedPayload(BaseModel):
    """Payload specific to team.member_added event."""

    team_id: str
    team_name: str
    role: str
    inviter_id: str
    inviter_name: str
    invited_id: str
    invited_name: str
    title: str
    body: str
