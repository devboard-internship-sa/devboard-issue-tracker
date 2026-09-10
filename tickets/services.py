import uuid
from typing import Any, Dict, List

from rest_framework.exceptions import NotFound, ValidationError

from attachments.services import EntityAttachmentService
from integrations.dispatchers import TicketEventDispatcher
from integrations.schemas import FieldChangePayload, TicketItemChangePayload
from shared.repositories.label_repository import LabelRepository
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket, TicketStatus
from users.models import User


class TicketService:
    @staticmethod
    async def validate_ticket_relations(
        project_id: str | uuid.UUID, data: Dict[str, Any]
    ) -> None:
        """Validates the existence and project associations of related entities"""
        project = await ProjectRepository.get_by_id(project_id=project_id)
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

        ticket = await TicketRepository.create(
            project_id=project_id,
            data=data,
            created_by_user=user,
        )

        await TicketEventDispatcher.dispatch_ticket_created(ticket=ticket, actor=user)

        if ticket.assignee and ticket.assignee_id != user.id:
            await TicketEventDispatcher.dispatch_ticket_assigned(
                ticket=ticket, actor=user, assignee=ticket.assignee
            )

        return ticket

    @staticmethod
    async def list_filtered_tickets(
        project_id: str | None, filters: Dict[str, Any]
    ) -> List[Ticket]:
        """Retrieves tickets in a project matching any combination of filters."""
        return await TicketRepository.get_filtered_tickets(
            project_id=project_id,
            type=filters.get("type"),
            status=filters.get("status"),
            priority=filters.get("priority"),
            assignee_id=filters.get("assignee_id"),
            parent_id=filters.get("parent_id"),
            sprint_id=filters.get("sprint_id"),
        )

    @staticmethod
    async def bulk_update_tickets(
        project_id: str | uuid.UUID, data: Dict[str, Any], actor: User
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

        old_ticket_map = await TicketRepository.get_snapshots_for_bulk_update(
            project_id=project_id, ticket_ids=ticket_ids
        )

        updated_tickets = await TicketRepository.bulk_update(
            project_id=project_id,
            ticket_ids=ticket_ids,
            update_data=update_data,
        )

        items = []
        for ticket in updated_tickets:
            ticket_id = str(ticket.id)
            old_state = old_ticket_map.get(ticket_id, {})

            ticket_changes = {}

            # Calculate diffs for all updated fields
            for field, new_val in update_data.items():
                old_val = old_state.get(field)

                old_cmp = str(old_val) if isinstance(old_val, uuid.UUID) else old_val
                new_cmp = str(new_val) if isinstance(new_val, uuid.UUID) else new_val

                if old_cmp != new_cmp:
                    ticket_changes[field] = FieldChangePayload(old=old_cmp, new=new_cmp)

            if ticket_changes:
                project_key = ticket.project.key
                items.append(
                    TicketItemChangePayload(
                        ticket_id=ticket_id,
                        ticket_key=f"{project_key}-{ticket.number}",
                        story_points=ticket.story_points,
                        changes=ticket_changes,
                    )
                )

            # Check and dispatch individual assignee notification
            if "assignee_id" in ticket_changes and ticket_changes["assignee_id"].new:
                if ticket.assignee and ticket.assignee_id != actor.id:
                    await TicketEventDispatcher.dispatch_ticket_assigned(
                        ticket=ticket,
                        actor=actor,
                        assignee=ticket.assignee,
                    )

            # Check and dispatch ticket completion event for analytics/burndown
            if (
                "status" in ticket_changes
                and ticket_changes["status"].new == TicketStatus.DONE
            ):
                old_status = ticket_changes["status"].old
                if old_status != TicketStatus.DONE:
                    await TicketEventDispatcher.dispatch_ticket_completed(
                        ticket=ticket,
                        actor=actor,
                        old_status=old_status,
                    )

        if items:
            await TicketEventDispatcher.dispatch_ticket_bulk_updated(
                project_id=project_id,
                actor=actor,
                applied_updates=update_data,
                items=items,
            )

        return updated_tickets

    @staticmethod
    async def soft_delete_ticket(ticket_id: str | uuid.UUID, actor: User) -> None:
        """Validates ticket existence and performs cascading soft-deletion with file cleanup."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not ticket:
            raise NotFound({"message": "Ticket not found."})

        deleted, file_ids = await TicketRepository.soft_delete(ticket_id=ticket_id)
        if not deleted:
            raise ValidationError({"message": "Failed to delete the ticket."})

        await EntityAttachmentService.bulk_delete_files(file_ids)

        await TicketEventDispatcher.dispatch_ticket_deleted(
            ticket=ticket,
            actor=actor,
        )

    @staticmethod
    async def update_ticket(
        ticket_id: str | uuid.UUID,
        data: Dict[str, Any],
        user: User,
    ) -> Ticket:
        """Validates ticket relationships, updates ticket and dispatches change diff."""
        old_ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not old_ticket:
            raise NotFound({"message": "Ticket not found."})

        await TicketService.validate_ticket_relations(
            project_id=old_ticket.project_id, data=data
        )

        updated_ticket = await TicketRepository.update_ticket(
            ticket_id=ticket_id, update_data=data
        )

        old_label_set = {str(label.id) for label in old_ticket.labels.all()}

        changes = {}
        for field, new_val in data.items():
            if field == "label_ids":
                new_label_set = {str(label_id) for label_id in (new_val or [])}

                if old_label_set != new_label_set:
                    changes["labels"] = FieldChangePayload(
                        old=list(old_label_set),
                        new=list(new_label_set),
                    )
                continue

            old_val = getattr(old_ticket, field, None)

            old_cmp = str(old_val) if isinstance(old_val, uuid.UUID) else old_val
            new_cmp = str(new_val) if isinstance(new_val, uuid.UUID) else new_val

            if old_cmp != new_cmp:
                changes[field] = FieldChangePayload(old=old_cmp, new=new_cmp)

        if changes:
            await TicketEventDispatcher.dispatch_ticket_updated(
                ticket=updated_ticket, actor=user, changes=changes
            )

        if "assignee_id" in changes and changes["assignee_id"].new:
            if updated_ticket.assignee and updated_ticket.assignee_id != user.id:
                await TicketEventDispatcher.dispatch_ticket_assigned(
                    ticket=updated_ticket,
                    actor=user,
                    assignee=updated_ticket.assignee,
                )

        if "status" in changes and changes["status"].new == TicketStatus.DONE:
            if changes["status"].old != TicketStatus.DONE:
                await TicketEventDispatcher.dispatch_ticket_completed(
                    ticket=updated_ticket, actor=user, old_status=changes["status"].old
                )

        return updated_ticket
