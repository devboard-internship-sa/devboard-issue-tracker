import uuid
from typing import List

from django.utils import timezone

from sprints.models import Sprint, SprintStatus
from users.models import User


class SprintRepository:
    @staticmethod
    async def get_by_id(sprint_id: str | uuid.UUID) -> Sprint | None:
        return (
            await Sprint.objects.filter(pk=sprint_id, deleted_at__isnull=True)
            .select_related("project", "created_by")
            .afirst()
        )

    @staticmethod
    async def create(
        project_id: str | uuid.UUID, created_by: User, data: dict
    ) -> Sprint:
        return await Sprint.objects.acreate(
            project_id=project_id,
            created_by=created_by,
            status=SprintStatus.PLANNED,
            **data,
        )

    @staticmethod
    async def get_sprints_by_project_id(
        project_id: str | uuid.UUID, status: SprintStatus | None = None
    ) -> List[Sprint]:
        """Retrieves all sprints in a project."""
        queryset = Sprint.objects.filter(
            project_id=project_id, deleted_at__isnull=True
        ).select_related("project", "created_by")

        if status is not None:
            queryset = queryset.filter(status=status)

        return [sprint async for sprint in queryset]

    @staticmethod
    async def update_sprint_status(
        sprint_id: str | uuid.UUID, status: SprintStatus
    ) -> bool:
        """Updates sprint status."""
        updated_count = await Sprint.objects.filter(
            pk=sprint_id, deleted_at__isnull=True
        ).aupdate(status=status)
        return updated_count > 0

    @staticmethod
    async def soft_delete_sprint(sprint_id: str | uuid.UUID) -> bool:
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return False

        sprint.deleted_at = timezone.now()
        await sprint.asave(update_fields=["deleted_at"])
        return True
