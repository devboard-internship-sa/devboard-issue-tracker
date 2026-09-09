from typing import Any, Dict

from integrations.client import IntegrationClient
from integrations.schemas import (
    EventType,
    TicketCreatedPayload,
    TicketDeletedPayload,
    TicketLabelPayload,
    TicketUpdatedPayload,
)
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
