from integrations.client import IntegrationClient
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
        inviter_name = (
            f"{inviter.first_name} {inviter.last_name}".strip() or inviter.username
        )
        invited_name = (
            f"{invited.first_name} {invited.last_name}".strip() or invited.username
        )

        payload = ProjectMemberAddedPayload(
            project_id=str(project.id),
            project_name=project.name,
            role=role,
            inviter_id=str(inviter.id),
            inviter_name=inviter_name,
            invited_id=str(invited.id),
            invited_name=invited_name,
            title=f"Added to {project.name} project",
            body=f"{inviter_name} invited you to join the {project.name} project as a {role}.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.PROJECT_MEMBER_ADDED,
            project_id=project.id,
            user_id=inviter.id,
            recipient_ids=[invited.id],
            payload=payload.model_dump(mode="json"),
        )
