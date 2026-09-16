import string

from integrations.client import IntegrationClient
from integrations.dispatchers import BaseEventDispatcher
from integrations.schemas import (
    EventType,
    SprintPayload,
)
from shared.repositories.project_repository import ProjectRepository
from sprints.models import Sprint
from users.models import User


class SprintEventDispatcher:
    @staticmethod
    async def dispatch_sprint_event(
        sprint: Sprint, actor: User, event_type: EventType
    ) -> bool:
        """Dispatches all sprint lifecycle events: created, started, completed, deleted."""
        actor_name = BaseEventDispatcher.get_user_display_name(actor, True)

        if event_type in (EventType.SPRINT_STARTED, EventType.SPRINT_COMPLETED):
            recipient_ids = await ProjectRepository.get_member_ids(
                project_id=sprint.project_id,
                exclude_user_id=actor.id,
            )
        else:
            recipient_ids = []

        action = event_type.value.split(".")[-1]
        formatted_sprint = string.capwords(sprint.name)
        formatted_project = string.capwords(sprint.project.name)

        payload = SprintPayload(
            project_id=str(sprint.project_id),
            project_name=formatted_project,
            sprint_id=str(sprint.id),
            sprint_name=sprint.name,
            status=sprint.status,
            actor_id=str(actor.id),
            actor_name=actor_name,
            start_date=sprint.start_date,
            end_date=sprint.end_date,
            created_at=sprint.created_at,
            title=f"{formatted_sprint} {action}",
            body=f"{actor_name} {action} {formatted_sprint} in project {formatted_project}.",
        )

        return await IntegrationClient.push_event(
            event_type=event_type,
            team_id=sprint.project.team_id,
            project_id=sprint.project_id,
            user_id=actor.id,
            recipient_ids=recipient_ids,
            payload=payload.model_dump(mode="json"),
        )
