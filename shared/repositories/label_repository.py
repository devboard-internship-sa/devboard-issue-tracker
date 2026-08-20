import uuid
from typing import List

from labels.models import Label


class LabelRepository:
    @staticmethod
    async def get_by_id(label_id: str | uuid.UUID) -> Label | None:
        return (
            await Label.objects.filter(pk=label_id).select_related("project").afirst()
        )

    @staticmethod
    async def create(project_id: str | uuid.UUID, data: dict) -> Label:
        return await Label.objects.acreate(project_id=project_id, **data)

    @staticmethod
    async def delete(label_id: str | uuid.UUID) -> bool:
        label = await Label.objects.filter(pk=label_id).afirst()

        if not label:
            return False

        await label.adelete()
        return True

    @staticmethod
    async def get_labels_by_project_id(
        project_id: str | uuid.UUID,
    ) -> List[Label]:
        """Retrieves all labels in a project."""
        queryset = Label.objects.filter(project_id=project_id).select_related("project")

        return [label async for label in queryset]

    @staticmethod
    async def validate_labels_exist(
        project_id: str | uuid.UUID, label_ids: list[str | uuid.UUID]
    ) -> bool:
        """Returns True if ALL provided label IDs exist in the project."""
        if not label_ids:
            return True

        unique_ids = set(label_ids)
        count = await Label.objects.filter(
            pk__in=unique_ids, project_id=project_id
        ).acount()

        return count == len(unique_ids)
