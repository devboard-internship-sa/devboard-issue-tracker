import uuid
from typing import Any, Dict, List

from rest_framework.exceptions import NotFound, ValidationError

from shared.repositories.label_repository import LabelRepository
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket, TicketPriority, TicketStatus, TicketType
from users.models import User


class TicketService:
    @staticmethod
    async def validate_ticket_relations(
        project_id: str | uuid.UUID, data: Dict[str, Any]
    ) -> None:
        """Validates the existence and project associations of related entities"""
        project = await ProjectRepository.get_project_by_id(project_id=project_id)
        if not project:
            raise ValidationError({"message": "Project not found."})

        assignee_id = data.get("assignee_id")
        if assignee_id:
            membership = await ProjectRepository.get_project_membership(
                project_id=project_id, user_id=assignee_id
            )

            if not membership:
                raise ValidationError(
                    {
                        "assignee_id": "Assignee does not exist or is not an active member of this project."
                    }
                )

        sprint_id = data.get("sprint_id")
        if sprint_id:
            sprint = await SprintRepository.get_by_id(sprint_id)
            if not sprint or str(sprint.project_id) != str(project_id):
                raise ValidationError({"message": "Sprint not found in this project."})

        parent_id = data.get("parent_id")
        if parent_id:
            parent = await TicketRepository.get_by_id(parent_id, simple=True)
            if not parent or str(parent.project_id) != str(project_id):
                raise ValidationError(
                    {"message": "Parent ticket not found in this project."}
                )

        label_ids = data.get("label_ids", [])
        if label_ids:
            valid = await LabelRepository.validate_labels_exist(project_id, label_ids)
            if not valid:
                raise ValidationError(
                    {"label_ids": "One or more labels do not exist in this project."}
                )

    @staticmethod
    async def create_ticket(
        project_id: str | uuid.UUID,
        data: Dict[str, Any],
        user: User,
    ) -> Ticket:
        """Validates the existence and project associations and creates the ticket"""
        await TicketService.validate_ticket_relations(project_id=project_id, data=data)

        return await TicketRepository.create(
            project_id=project_id,
            data=data,
            created_by_user=user,
        )

    @staticmethod
    async def list_filtered_tickets(
        project_id: str | None, data: Dict[str, Any]
    ) -> List[Ticket]:
        """Retrieves tickets in a project matching any combination of filters."""
        await TicketService.validate_ticket_relations(project_id=project_id, data=data)

        status = data.get("status", None)
        type = data.get("type", None)
        priority = data.get("priority", None)

        if status and status not in TicketStatus.values:
            raise ValidationError(
                {
                    "status": f"Invalid status '{status}'. Allowed choices: {TicketStatus.values}"
                }
            )

        if type and type not in TicketType.values:
            raise ValidationError(
                {"type": f"Invalid type '{type}'. Allowed choices: {TicketType.values}"}
            )

        if priority and priority not in TicketPriority.values:
            raise ValidationError(
                {
                    "priority": f"Invalid priority '{priority}'. Allowed choices: {TicketPriority.values}"
                }
            )

        return await TicketRepository.get_filtered_tickets(
            project_id=project_id,
            type=type,
            status=status,
            priority=priority,
            assignee_id=data.get("assignee_id", None),
            parent_id=data.get("parent_id", None),
            sprint_id=data.get("sprint_id", None),
        )

    @staticmethod
    async def bulk_update_tickets(
        project_id: str | uuid.UUID, data: Dict[str, Any]
    ) -> List[Ticket]:
        """Validates existence and project associations, then bulk updates tickets."""
        update_data = data.copy()
        ticket_ids = update_data.pop("ticket_ids", [])

        if not ticket_ids:
            raise ValidationError(
                {"ticket_ids": "At least one ticket ID must be provided."}
            )

        valid = await TicketRepository.validate_tickets_exist(project_id, ticket_ids)
        if not valid:
            raise ValidationError(
                {"ticket_ids": "One or more tickets do not exist in this project."}
            )

        await TicketService.validate_ticket_relations(
            project_id=project_id, data=update_data
        )

        return await TicketRepository.bulk_update(
            project_id=project_id,
            ticket_ids=ticket_ids,
            update_data=update_data,
        )

    @staticmethod
    async def soft_delete_ticket(ticket_id: str | uuid.UUID) -> None:
        """Validates ticket existence and performs cascading soft-deletion."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not ticket:
            raise NotFound({"message": "Ticket not found."})

        deleted = await TicketRepository.soft_delete(ticket_id=ticket_id)
        if not deleted:
            raise ValidationError({"message": "Failed to delete the ticket."})

    @staticmethod
    async def update_ticket(
        ticket_id: str | uuid.UUID,
        data: Dict[str, Any],
    ) -> Ticket:
        """Validates ticket relationships and updates single ticket."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not ticket:
            raise ValidationError({"message": "Ticket not found."})

        await TicketService.validate_ticket_relations(
            project_id=ticket.project_id, data=data
        )

        return await TicketRepository.update_ticket(
            ticket_id=ticket_id, update_data=data
        )
