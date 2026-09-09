from integrations.client import IntegrationClient
from integrations.schemas import EventType, LabelPayload
from labels.models import Label
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket
from users.models import User


class LabelEventDispatcher:
    @classmethod
    async def dispatch_label_event(
        cls,
        ticket: Ticket,
        label: Label,
        actor: User,
        event_type: EventType,
    ) -> bool:
        """Dispatches label.added or label.removed events."""
        actor_name = f"{actor.first_name} {actor.last_name}".strip() or actor.username
        action = "added to" if event_type == EventType.LABEL_ADDED else "removed from"

        ticket_key = await TicketRepository.get_ticket_key(ticket.id)

        payload = LabelPayload(
            project_id=str(ticket.project_id),
            ticket_id=str(ticket.id),
            ticket_key=ticket_key,
            ticket_title=ticket.title,
            label_id=str(label.id),
            label_name=label.name,
            label_color=label.color,
            actor_id=str(actor.id),
            actor_name=actor_name,
            title=f"Label {label.name} {action} {ticket_key}",
            body=f"{actor_name} {event_type.value.split('.')[-1]} label '{label.name}' on {ticket_key}.",
        )

        return await IntegrationClient.push_event(
            event_type=event_type,
            project_id=ticket.project_id,
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )
