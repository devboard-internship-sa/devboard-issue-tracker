import uuid
from typing import Any, Dict, List, Optional, Tuple

from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch, QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound

from attachments.models import EntityType
from comments.models import Comment
from labels.models import Label
from projects.models import Project
from shared.repositories.attachment_repository import (
    EntityAttachmentRepository,
    with_entity_attachments,
)
from shared.repositories.registry import register_repository
from shared.repositories.user_repository import get_user_with_avatar_prefetch
from sprints.models import SprintStatus
from tickets.models import Ticket, TicketPriority, TicketStatus, TicketType
from users.models import User


@register_repository(EntityType.TICKET)
class TicketRepository:
    @staticmethod
    def _base_queryset() -> QuerySet[Ticket]:
        """Base queryset that prefetches relations"""
        active_labels_prefetch = Prefetch(
            "labels",
            queryset=Label.objects.order_by("name"),
        )
        qs = (
            Ticket.objects.filter(deleted_at__isnull=True)
            .select_related(
                "project",
                "sprint",
                "parent",
            )
            .prefetch_related(
                active_labels_prefetch,
                get_user_with_avatar_prefetch("assignee"),
                get_user_with_avatar_prefetch("created_by"),
            )
        )

        return with_entity_attachments(qs, entity_type=EntityType.TICKET)

    @staticmethod
    async def get_by_id(
        ticket_id: str | uuid.UUID, simple: bool = True
    ) -> Optional[Ticket]:
        """Retrieves a single ticket by id."""
        if simple:
            queryset = Ticket.objects.filter(deleted_at__isnull=True)
        else:
            queryset = TicketRepository._base_queryset()

        return await queryset.filter(pk=ticket_id).afirst()

    @staticmethod
    async def get_ticket_key(ticket_id: str | uuid.UUID) -> str:
        """Fetches only the formatted ticket key (e.g. 'OR-104')"""
        data = (
            await Ticket.objects.filter(id=ticket_id, deleted_at__isnull=True)
            .values("project__key", "number")
            .afirst()
        )

        if not data:
            return None

        return f"{data['project__key']}-{data['number']}"

    @staticmethod
    async def get_filtered_tickets(
        project_id: str | uuid.UUID,
        type: Optional[TicketType] = None,
        status: Optional[TicketStatus] = None,
        assignee_id: Optional[str | uuid.UUID] = None,
        priority: Optional[TicketPriority] = None,
        parent_id: Optional[str | uuid.UUID] = None,
        sprint_id: Optional[str | uuid.UUID] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Ticket], int]:
        """Retrieves paginated tickets in a project matching any combination of filters."""
        queryset = TicketRepository._base_queryset().filter(project_id=project_id)

        if type:
            queryset = queryset.filter(type=type)
        if status:
            queryset = queryset.filter(status=status)
        if assignee_id:
            queryset = queryset.filter(assignee_id=assignee_id)
        if priority:
            queryset = queryset.filter(priority=priority)
        if parent_id:
            queryset = queryset.filter(parent_id=parent_id)
        if sprint_id:
            queryset = queryset.filter(sprint_id=sprint_id)

        total = await queryset.acount()
        tickets = [ticket async for ticket in queryset[offset : offset + limit]]
        return tickets, total

    @staticmethod
    async def get_backlog_tickets(
        project_id: str | uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Ticket], int]:
        """Retrieves paginated unassigned backlog tickets."""
        queryset = TicketRepository._base_queryset().filter(
            project_id=project_id, sprint__isnull=True
        )

        total = await queryset.acount()
        tickets = [ticket async for ticket in queryset[offset : offset + limit]]
        return tickets, total

    @staticmethod
    async def get_active_sprint_tickets(
        project_id: str | uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Ticket], int]:
        """Retrieves paginated tickets assigned to the project's current active sprint."""
        queryset = TicketRepository._base_queryset().filter(
            project_id=project_id,
            sprint__status=SprintStatus.ACTIVE,
            sprint__deleted_at__isnull=True,
        )
        total = await queryset.acount()
        tickets = [ticket async for ticket in queryset[offset : offset + limit]]
        return tickets, total

    @staticmethod
    async def create(
        project_id: str | uuid.UUID, data: Dict[str, Any], created_by_user: User
    ) -> Ticket:
        """
        Atomically locks the Project, increments project.ticket_counter,
        creates the ticket instance, attach labels, and returns
        the ticket with all preloaded relations.
        """
        label_ids = data.pop("label_ids", [])
        assignee_id = data.pop("assignee_id", None)
        sprint_id = data.pop("sprint_id", None)
        parent_id = data.pop("parent_id", None)

        @sync_to_async
        def _atomic_create() -> uuid.UUID:
            with transaction.atomic():
                # Lock project row to prevent race conditions on ticket_counter
                project = (
                    Project.objects.select_for_update()
                    .filter(pk=project_id, deleted_at__isnull=True)
                    .first()
                )
                if not project:
                    raise ValidationError({"message": "Project not found."})

                project.ticket_counter += 1
                project.save(update_fields=["ticket_counter"])

                ticket = Ticket(
                    project=project,
                    number=project.ticket_counter,
                    created_by=created_by_user,
                    assignee_id=assignee_id,
                    sprint_id=sprint_id,
                    parent_id=parent_id,
                    **data,
                )

                if ticket.status == TicketStatus.DONE:
                    ticket.closed_at = timezone.now()

                ticket.clean()
                ticket.save()

                if label_ids:
                    ticket.labels.set(label_ids)

                return ticket.id

        created_ticket_id = await _atomic_create()
        return await TicketRepository.get_by_id(created_ticket_id, simple=False)

    @staticmethod
    async def update_ticket(
        ticket_id: str | uuid.UUID,
        update_data: Dict[str, Any],
    ) -> Ticket:
        """Atomically updates a ticket and preloads relations."""
        payload = update_data.copy()
        labels = payload.pop("label_ids", None)

        @sync_to_async
        def _atomic_update() -> None:
            with transaction.atomic():
                ticket = (
                    Ticket.objects.select_for_update()
                    .filter(pk=ticket_id, deleted_at__isnull=True)
                    .first()
                )

                if not ticket:
                    raise NotFound(detail=f"Ticket with id {ticket_id} not found.")

                for attr, val in payload.items():
                    setattr(ticket, attr, val)

                    # Clear relation cache if an FK ID changed
                    if attr.endswith("_id"):
                        relation_name = attr[:-3]
                        try:
                            field = ticket._meta.get_field(relation_name)
                            if field.is_cached(ticket):
                                field.delete_cached_value(ticket)
                        except Exception:
                            pass

                ticket.clean()
                ticket.save()

                if labels is not None:
                    ticket.labels.set(labels)

        await _atomic_update()
        return await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)

    @staticmethod
    async def bulk_update(
        project_id: str | uuid.UUID,
        ticket_ids: List[str | uuid.UUID],
        update_data: Dict[str, Any],
    ) -> List[Ticket]:
        """Atomically updates multiple tickets and cascades
        sprint moves to all direct and nested child subtasks."""

        @sync_to_async
        def _atomic_bulk_update() -> None:
            with transaction.atomic():
                payload = update_data.copy()
                now = timezone.now()

                if "status" in payload:
                    if payload["status"] == TicketStatus.DONE:
                        payload["closed_at"] = now
                    else:
                        payload["closed_at"] = None

                payload["updated_at"] = now

                # Update the primary selected tickets
                Ticket.objects.filter(
                    pk__in=ticket_ids,
                    project_id=project_id,
                    deleted_at__isnull=True,
                ).update(**payload)

                # If sprint_id changed, cascade down the entire descendant tree
                if "sprint_id" in payload:
                    all_child_ids = set()

                    for tid in ticket_ids:
                        hierarchy_ids = TicketRepository._get_cascade_ticket_ids(tid)
                        all_child_ids.update(hierarchy_ids)

                    if all_child_ids:
                        Ticket.objects.filter(
                            pk__in=all_child_ids,
                            project_id=project_id,
                            deleted_at__isnull=True,
                        ).update(
                            sprint_id=payload["sprint_id"],
                            updated_at=now,
                        )

        await _atomic_bulk_update()

        updated_queryset = TicketRepository._base_queryset().filter(
            pk__in=ticket_ids,
            project_id=project_id,
        )
        return [ticket async for ticket in updated_queryset]

    @staticmethod
    async def validate_tickets_exist(
        project_id: str | uuid.UUID, ticket_ids: List[str | uuid.UUID]
    ) -> bool:
        """Returns True if ALL provided tickets IDs exist in the project."""
        if not ticket_ids:
            return True

        unique_ids = set(ticket_ids)
        count = await Ticket.objects.filter(
            pk__in=unique_ids,
            project_id=project_id,
            deleted_at__isnull=True,
        ).acount()

        return count == len(unique_ids)

    @staticmethod
    async def get_snapshots_for_bulk_update(
        project_id: str | uuid.UUID,
        ticket_ids: List[str | uuid.UUID],
    ) -> Dict[str, Dict[str, Any]]:
        """Returns a lookup dictionary mapping ticket_id (str) -> dict of tracked fields."""
        queryset = Ticket.objects.filter(
            pk__in=ticket_ids,
            project_id=project_id,
            deleted_at__isnull=True,
        ).values("id", "status", "assignee_id", "sprint_id")

        return {str(row["id"]): row async for row in queryset}

    @staticmethod
    def _get_cascade_ticket_ids(root_ticket_id: uuid.UUID | str) -> List[uuid.UUID]:
        """Collects the root ticket ID and all direct and indirect subtask IDs."""
        direct_children = list(
            Ticket.objects.filter(
                parent_id=root_ticket_id, deleted_at__isnull=True
            ).values_list("id", flat=True)
        )
        sub_children = list(
            Ticket.objects.filter(
                parent_id__in=direct_children, deleted_at__isnull=True
            ).values_list("id", flat=True)
        )
        return [uuid.UUID(str(root_ticket_id))] + direct_children + sub_children

    @staticmethod
    async def soft_delete(ticket: Ticket) -> Tuple[bool, List[str]]:
        """
        Atomically soft-deletes a ticket and cascades the soft-deletion
        to all of its direct and indirect child tickets.
        """

        @sync_to_async
        def _atomic_soft_delete() -> bool:
            with transaction.atomic():
                ticket_ids = TicketRepository._get_cascade_ticket_ids(ticket.id)
                now = timezone.now()

                updated_tickets = Ticket.objects.filter(
                    pk__in=ticket_ids, deleted_at__isnull=True
                ).update(deleted_at=now, updated_at=now)

                if updated_tickets == 0:
                    return False, []

                ticket.deleted_at = now
                ticket.updated_at = now

                # Find associated comments and soft delete them
                comment_ids = list(
                    Comment.objects.filter(
                        ticket_id__in=ticket_ids, deleted_at__isnull=True
                    ).values_list("id", flat=True)
                )

                if comment_ids:
                    Comment.objects.filter(pk__in=comment_ids).update(
                        deleted_at=now, updated_at=now
                    )

                ticket_file_ids = (
                    EntityAttachmentRepository.get_file_ids_for_entity_map(
                        {
                            EntityType.TICKET: ticket_ids,
                            EntityType.COMMENT: comment_ids,
                        }
                    )
                )
                return True, ticket_file_ids

        return await _atomic_soft_delete()
