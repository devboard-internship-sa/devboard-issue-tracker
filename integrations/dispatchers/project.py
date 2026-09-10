import string

from integrations.client import IntegrationClient
from integrations.dispatchers import BaseEventDispatcher
from integrations.schemas import (
    EventType,
    ProjectMemberAddedPayload,
)
from projects.models import Project
from users.models import User


class ProjectEventDispatcher:
    @staticmethod
    async def dispatch_project_member_added(
        project: Project, inviter: User, invited: User, role: str
    ) -> bool:
        """Dispatches 'project.member_added' to notify the added project member."""
        inviter_name = BaseEventDispatcher.get_user_display_name(inviter, True)
        invited_name = BaseEventDispatcher.get_user_display_name(invited, True)

        formatted_project = string.capwords(project.name)

        payload = ProjectMemberAddedPayload(
            project_id=str(project.id),
            project_name=project.name,
            role=role,
            inviter_id=str(inviter.id),
            inviter_name=inviter_name,
            invited_id=str(invited.id),
            invited_name=invited_name,
            title=f"Added to {formatted_project} project",
            body=f"{inviter_name} invited you to join the {formatted_project} project as a {role.capitalize()}.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.PROJECT_MEMBER_ADDED,
            team_id=project.team_id,
            project_id=project.id,
            user_id=inviter.id,
            recipient_ids=[invited.id],
            payload=payload.model_dump(mode="json"),
        )
