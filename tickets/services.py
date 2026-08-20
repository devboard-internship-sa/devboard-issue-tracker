import uuid
from typing import Any, Dict

from rest_framework.exceptions import ValidationError

from shared.repositories.label_repository import LabelRepository
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket
from users.models import User


class TicketService:
    @staticmethod
    async def validate_ticket_relations(
        project_id: str | uuid.UUID, data: Dict[str, Any]
    ) -> None:
        """Validates the existence and project associations of related entities"""
        project = await ProjectRepository.get_project_by_id(project_id=project_id)
        if not project:
            raise ValidationError({"project": "Project not found."})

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
                raise ValidationError(
                    {"sprint_id": "Sprint not found in this project."}
                )

        parent_id = data.get("parent_id")
        if parent_id:
            parent = await TicketRepository.get_by_id(parent_id)
            if not parent or str(parent.project_id) != str(project_id):
                raise ValidationError(
                    {"parent_id": "Parent ticket not found in this project."}
                )

        label_ids = data.get("label_ids", [])
        if label_ids:
            valid = await LabelRepository.validate_labels_exist(project_id, label_ids)
            if not valid:
                raise ValidationError(
                    {"label_ids": "One or more labels do not exist in this project."}
                )

    @classmethod
    async def create_ticket(
        cls,
        project_id: str | uuid.UUID,
        data: Dict[str, Any],
        user: User,
    ) -> Ticket:
        """Validates the existence and project associations and creates the ticket"""
        await cls.validate_ticket_relations(project_id=project_id, data=data)

        return await TicketRepository.create(
            project_id=project_id,
            data=data,
            created_by_user=user,
        )
