import uuid
from typing import Any, Dict, List, Optional

from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models import Prefetch, QuerySet
from django.utils import timezone

from labels.models import Label
from projects.models import Project
from sprints.models import SprintStatus
from tickets.models import Ticket, TicketPriority, TicketStatus, TicketType
from users.models import User


class TicketRepository:
    @staticmethod
    def _base_queryset() -> QuerySet[Ticket]:
        """Base queryset that prefetches relations"""
        active_labels_prefetch = Prefetch(
            "labels",
            queryset=Label.objects.filter().order_by("name"),
        )
        return (
            Ticket.objects.filter(deleted_at__isnull=True)
            .select_related(
                "project",
                "sprint",
                "assignee",
                "created_by",
            )
            .prefetch_related(active_labels_prefetch)
        )

    @staticmethod
    async def get_by_id(ticket_id: str | uuid.UUID) -> Optional[Ticket]:
        """Retrieves a single ticket by id with all related entities loaded."""
        tickets = TicketRepository._base_queryset()
        return await tickets.filter(pk=ticket_id).afirst()

    @staticmethod
    async def get_filtered_tickets(
        project_id: str | uuid.UUID,
        type: Optional[TicketType] = None,
        status: Optional[TicketStatus] = None,
        assignee_id: Optional[str | uuid.UUID] = None,
        priority: Optional[TicketPriority] = None,
        parent_id: Optional[str | uuid.UUID] = None,
        sprint_id: Optional[str | uuid.UUID] = None,
    ) -> List[Ticket]:
        """Retrieves tickets in a project matching any combination of filters."""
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

        return [ticket async for ticket in queryset]

    @staticmethod
    async def get_backlog_tickets(project_id: str | uuid.UUID) -> List[Ticket]:
        """Retrieves unassigned backlog tickets."""
        queryset = TicketRepository._base_queryset().filter(
            project_id=project_id, sprint__isnull=True
        )

        return [ticket async for ticket in queryset]

    @staticmethod
    async def get_active_sprint_tickets(project_id: str | uuid.UUID) -> List[Ticket]:
        """Retrieves tickets assigned to the project's current active sprint."""
        queryset = TicketRepository._base_queryset().filter(
            project_id=project_id,
            sprint__status=SprintStatus.ACTIVE,
            sprint__deleted_at__isnull=True,
        )

        return [ticket async for ticket in queryset]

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
                    raise ValueError("Project not found.")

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
        return await TicketRepository.get_by_id(created_ticket_id)
