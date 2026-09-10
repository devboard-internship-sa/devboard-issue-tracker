import uuid
from typing import Any, Dict, List

from integrations.client import IntegrationClient
from integrations.schemas import (
    AssignedTicketItem,
    EventType,
    TicketAssignedPayload,
    TicketBulkUpdatedPayload,
    TicketCreatedPayload,
    TicketDeletedPayload,
    TicketItemChangePayload,
    TicketLabelPayload,
    TicketUpdatedPayload,
)
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket
from users.models import User


class TicketEventDispatcher:
    @staticmethod
    async def dispatch_ticket_created(ticket: Ticket, actor: User) -> bool:
        """Dispatches the 'ticket.created' event."""
        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username
        ticket_key = (
            await TicketRepository.get_ticket_key(ticket.id)
            or f"Ticket-{ticket.number}"
        )

        project_name = ticket.project.name

        sprint_name = None
        if ticket.sprint_id and hasattr(ticket, "sprint") and ticket.sprint:
            sprint_name = ticket.sprint.name

        assignee_name = None
        if ticket.assignee_id and hasattr(ticket, "assignee") and ticket.assignee:
            assignee_name = (
                f"{ticket.assignee.first_name} {ticket.assignee.last_name}".strip()
                or ticket.assignee.username
            )

        labels_payload = [
            TicketLabelPayload(
                id=str(label.id),
                name=label.name,
                color=getattr(label, "color", None),
            )
            for label in ticket.labels.all()
        ]

        payload = TicketCreatedPayload(
            project_id=str(ticket.project_id),
            project_name=project_name,
            ticket_id=str(ticket.id),
            ticket_key=ticket_key,
            ticket_title=ticket.title,
            actor_id=str(actor.id),
            actor_name=actor_name,
            ticket_type=ticket.type,
            priority=ticket.priority,
            status=ticket.status,
            story_points=ticket.story_points,
            assignee_id=str(ticket.assignee_id) if ticket.assignee_id else None,
            assignee_name=assignee_name,
            sprint_id=str(ticket.sprint_id) if ticket.sprint_id else None,
            sprint_name=sprint_name,
            parent_id=str(ticket.parent_id) if ticket.parent_id else None,
            labels=labels_payload,
            title=f"Created {ticket_key}",
            body=f"{actor_name} created {ticket.type} {ticket_key}: '{ticket.title}'.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TICKET_CREATED,
            project_id=ticket.project_id,
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )

    @staticmethod
    async def dispatch_ticket_updated(
        ticket: Ticket,
        actor: User,
        changes: Dict[str, Dict[str, Any]],
    ) -> bool:
        """Dispatches the 'ticket.updated' event with a diff of changed fields."""
        if not changes:
            return False

        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username
        ticket_key = (
            await TicketRepository.get_ticket_key(ticket.id)
            or f"Ticket-{ticket.number}"
        )

        project_name = ticket.project.name if ticket.project_id else None
        changed_fields_str = ", ".join(changes.keys())

        parent_key = None
        if ticket.parent_id:
            parent_key = await TicketRepository.get_ticket_key(ticket.parent_id)

        payload = TicketUpdatedPayload(
            project_id=str(ticket.project_id),
            project_name=project_name,
            ticket_id=str(ticket.id),
            ticket_key=ticket_key,
            ticket_title=ticket.title,
            actor_id=str(actor.id),
            actor_name=actor_name,
            changes=changes,
            parent_id=str(ticket.parent_id) if ticket.parent_id else None,
            parent_key=parent_key,
            closed_at=ticket.closed_at,
            title=f"Updated {ticket_key}",
            body=f"{actor_name} updated {changed_fields_str} on {ticket_key}.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TICKET_UPDATED,
            project_id=ticket.project_id,
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )

    @staticmethod
    async def dispatch_ticket_deleted(ticket: Ticket, actor: User) -> bool:
        """Dispatches the 'ticket.deleted' event."""
        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username
        ticket_key = (
            await TicketRepository.get_ticket_key(ticket.id)
            or f"Ticket-{ticket.number}"
        )

        project_name = ticket.project.name

        payload = TicketDeletedPayload(
            project_id=str(ticket.project_id),
            project_name=project_name,
            ticket_id=str(ticket.id),
            ticket_key=ticket_key,
            ticket_title=ticket.title,
            actor_id=str(actor.id),
            actor_name=actor_name,
            ticket_type=ticket.type,
            status=ticket.status,
            title=f"Deleted {ticket_key}",
            body=f"{actor_name} deleted {ticket.type} {ticket_key}: '{ticket.title}'.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TICKET_DELETED,
            project_id=ticket.project_id,
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )

    @staticmethod
    async def dispatch_ticket_assigned(
        tickets: List[Ticket],
        actor: User,
        assignee: User,
    ) -> bool:
        """Dispatches 'ticket.assigned' for single or bulk ticket assignments."""
        if not tickets:
            return False

        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username
        assignee_name = (
            f"{assignee.first_name} {assignee.last_name}".strip() or assignee.username
        )

        project_name = (
            tickets[0].project.name
            if tickets[0].project_id and hasattr(tickets[0], "project")
            else None
        )

        ticket_items = []

        for ticket in tickets:
            ticket_key = f"{ticket.project.key}-{ticket.number}"
            ticket_items.append(
                AssignedTicketItem(
                    ticket_id=str(ticket.id),
                    ticket_key=ticket_key,
                    ticket_title=ticket.title,
                    ticket_type=ticket.type,
                    priority=ticket.priority,
                )
            )

        count = len(ticket_items)
        if count == 1:
            item = ticket_items[0]
            title = "Ticket assigned"
            body = f"{actor_name} assigned ticket [{item.ticket_key}] {item.ticket_title} to you."
        else:
            keys_preview = ", ".join(
                f"[{item.ticket_key}]" for item in ticket_items[:5]
            )
            if count > 5:
                keys_preview += f" +{count - 5} more"
            title = f"{count} tickets assigned"
            body = f"{actor_name} assigned {count} tickets to you: {keys_preview}."

        payload = TicketAssignedPayload(
            project_id=str(tickets[0].project_id),
            project_name=project_name,
            actor_id=str(actor.id),
            actor_name=actor_name,
            assigned_to_user_id=str(assignee.id),
            assigned_to_name=assignee_name,
            assigned_to_email=assignee.email,
            assigned_to_discord_id=getattr(assignee, "discord_id", None),
            assigned_to_slack_id=getattr(assignee, "slack_id", None),
            tickets=ticket_items,
            title=title,
            body=body,
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TICKET_ASSIGNED,
            project_id=tickets[0].project_id,
            user_id=actor.id,
            recipient_ids=[assignee.id],
            payload=payload.model_dump(mode="json"),
        )

    @staticmethod
    async def dispatch_ticket_bulk_updated(
        project_id: str | uuid.UUID,
        actor: User,
        applied_updates: Dict[str, Any],
        items: List[TicketItemChangePayload],
    ) -> bool:
        """Dispatches the 'ticket.bulk_updated' event carrying per-ticket diffs for analytics."""
        if not items:
            return False

        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username

        project = await ProjectRepository.get_by_id(project_id)
        project_name = project.name if project else None

        updated_fields_str = ", ".join(applied_updates.keys())

        clean_applied_updates = {
            k: str(v) if isinstance(v, uuid.UUID) else v
            for k, v in applied_updates.items()
        }

        payload = TicketBulkUpdatedPayload(
            project_id=str(project_id),
            project_name=project_name,
            actor_id=str(actor.id),
            actor_name=actor_name,
            affected_count=len(items),
            applied_updates=clean_applied_updates,
            items=items,
            title=f"Bulk updated {len(items)} tickets",
            body=f"{actor_name} updated {updated_fields_str} across {len(items)} tickets.",
        )

        return await IntegrationClient.push_event(
            event_type=EventType.TICKET_BULK_UPDATED,
            project_id=uuid.UUID(str(project_id)),
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )
