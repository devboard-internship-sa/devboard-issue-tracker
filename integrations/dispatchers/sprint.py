from integrations.client import IntegrationClient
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
        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username

        if event_type in (EventType.SPRINT_STARTED, EventType.SPRINT_COMPLETED):
            recipient_ids = await ProjectRepository.get_member_ids(
                project_id=sprint.project_id,
                exclude_user_id=actor.id,
            )
        else:
            recipient_ids = []

        action = event_type.value.split(".")[-1]

        payload = SprintPayload(
            project_id=str(sprint.project_id),
            project_name=sprint.project.name,
            sprint_id=str(sprint.id),
            sprint_name=sprint.name,
            actor_id=str(actor.id),
            actor_name=actor_name,
            start_date=sprint.start_date,
            end_date=sprint.end_date,
            title=f"{sprint.name} {action}",
            body=f"{actor_name} {action} {sprint.name} in project {sprint.project.name}.",
        )

        return await IntegrationClient.push_event(
            event_type=event_type,
            project_id=sprint.project_id,
            user_id=actor.id,
            recipient_ids=recipient_ids,
            payload=payload.model_dump(mode="json"),
        )
