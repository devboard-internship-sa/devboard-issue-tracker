import string

from integrations.client import IntegrationClient
from integrations.dispatchers import BaseEventDispatcher
from integrations.schemas import (
    EventType,
    TeamMemberAddedPayload,
)
from teams.models import Team
from users.models import User


class TeamEventDispatcher:
    @staticmethod
    async def dispatch_team_member_added(
        team: Team, inviter: User, invited: User, role: str
    ) -> bool:
        """Dispatches 'team.member_added' to notify the added team member."""
        inviter_name = BaseEventDispatcher.get_user_display_name(inviter, True)
        invited_name = BaseEventDispatcher.get_user_display_name(invited, True)

        formatted_team = string.capwords(team.name)

        payload = TeamMemberAddedPayload(
            team_id=str(team.id),
            team_name=team.name,
            role=role,
            inviter_id=str(inviter.id),
            inviter_name=inviter_name,
            invited_id=str(invited.id),
            invited_name=invited_name,
            title=f"Added to {formatted_team} team",
            body=f"{inviter_name} invited you to join the {formatted_team} team as a {role.capitalize()}.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TEAM_MEMBER_ADDED,
            team_id=team.id,
            user_id=inviter.id,
            recipient_ids=[invited.id],
            payload=payload.model_dump(mode="json"),
        )
