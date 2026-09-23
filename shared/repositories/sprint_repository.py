import uuid
from typing import List, Tuple

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from shared.repositories.user_repository import get_user_with_avatar_prefetch
from sprints.models import Sprint, SprintStatus
from tickets.models import Ticket, TicketStatus
from users.models import User


class SprintRepository:
    @staticmethod
    async def get_by_id(sprint_id: str | uuid.UUID) -> Sprint | None:
        return (
            await Sprint.objects.filter(pk=sprint_id, deleted_at__isnull=True)
            .select_related("project")
            .prefetch_related(get_user_with_avatar_prefetch("created_by"))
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
        project_id: str | uuid.UUID,
        status: SprintStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Sprint], int]:
        """Retrieves paginated sprints in a project, optionally filtered by status."""
        queryset = (
            Sprint.objects.filter(project_id=project_id, deleted_at__isnull=True)
            .select_related("project")
            .prefetch_related(get_user_with_avatar_prefetch("created_by"))
        )

        if status is not None:
            queryset = queryset.filter(status=status)

        total = await queryset.acount()
        sprints = [sprint async for sprint in queryset[offset : offset + limit]]
        return sprints, total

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
        """Atomically soft-deletes a sprint and moves all its tickets back to the backlog."""

        @sync_to_async
        def _atomic_delete() -> bool:
            with transaction.atomic():
                sprint = Sprint.objects.filter(
                    pk=sprint_id, deleted_at__isnull=True
                ).first()
                if not sprint:
                    return False

                now = timezone.now()

                sprint.deleted_at = now
                sprint.save(update_fields=["deleted_at"])

                Ticket.objects.filter(
                    sprint_id=sprint_id, deleted_at__isnull=True
                ).update(sprint_id=None, updated_at=now)

                return True

        return await _atomic_delete()

    @staticmethod
    async def complete_sprint(sprint_id: str | uuid.UUID) -> Tuple[bool, List[Ticket]]:
        """Atomically marks the sprint as COMPLETED and rolls over all
        unfinished tickets back to the backlog.
        """

        @sync_to_async
        def _atomic_complete() -> Tuple[bool, List[Ticket]]:
            with transaction.atomic():
                sprint = Sprint.objects.select_for_update().filter(pk=sprint_id).first()
                if not sprint or sprint.status != SprintStatus.ACTIVE:
                    return False, []

                now = timezone.now()
                sprint.status = SprintStatus.COMPLETED
                sprint.save(update_fields=["status"])

                unfinished_tickets_qs = Ticket.objects.filter(
                    sprint_id=sprint_id, deleted_at__isnull=True
                ).exclude(status=TicketStatus.DONE)

                rolled_over_tickets = list(unfinished_tickets_qs)

            if rolled_over_tickets:
                unfinished_tickets_qs.update(sprint_id=None, updated_at=now)

            return True, rolled_over_tickets

        return await _atomic_complete()
