import uuid
from typing import List, Tuple

from labels.models import Label
from tickets.models import Ticket


class LabelRepository:
    @staticmethod
    async def get_by_id(label_id: str | uuid.UUID) -> Label | None:
        return (
            await Label.objects.filter(
                pk=label_id,
                project__deleted_at__isnull=True,
                project__team__deleted_at__isnull=True,
            )
            .select_related("project")
            .afirst()
        )

    @staticmethod
    async def create(project_id: str | uuid.UUID, data: dict) -> Label:
        label = await Label.objects.acreate(project_id=project_id, **data)
        return await Label.objects.select_related("project").aget(pk=label.pk)

    @staticmethod
    async def delete(label_id: str | uuid.UUID) -> bool:
        label = await Label.objects.filter(
            pk=label_id,
            project__deleted_at__isnull=True,
        ).afirst()

        if not label:
            return False

        await label.adelete()
        return True

    @staticmethod
    async def get_labels_by_project_id(
        project_id: str | uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Label], int]:
        """Retrieves paginated labels in a project."""
        queryset = Label.objects.filter(
            project_id=project_id,
            project__deleted_at__isnull=True,
            project__team__deleted_at__isnull=True,
        ).select_related("project")

        total = await queryset.acount()
        labels = [label async for label in queryset[offset : offset + limit]]
        return labels, total

    @staticmethod
    async def validate_labels_exist(
        project_id: str | uuid.UUID, label_ids: list[str | uuid.UUID]
    ) -> bool:
        """Returns True if ALL provided label IDs exist in the project."""
        if not label_ids:
            return True

        unique_ids = set(label_ids)
        count = await Label.objects.filter(
            pk__in=unique_ids,
            project_id=project_id,
            project__deleted_at__isnull=True,
            project__team__deleted_at__isnull=True,
        ).acount()

        return count == len(unique_ids)

    @staticmethod
    async def attach_label(ticket: Ticket, label: Label) -> Ticket:
        """Attaches a label to a ticket."""
        await ticket.labels.aadd(label)
        return ticket

    @staticmethod
    async def detach_label(ticket: Ticket, label: Label) -> Ticket:
        """Detaches a label from a ticket."""
        await ticket.labels.aremove(label)
        return ticket
