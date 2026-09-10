import string

from integrations.client import IntegrationClient
from integrations.dispatchers import BaseEventDispatcher
from integrations.schemas import EventType, LabelPayload
from labels.models import Label
from tickets.models import Ticket
from users.models import User


class LabelEventDispatcher:
    @staticmethod
    async def dispatch_label_event(
        ticket: Ticket,
        label: Label,
        actor: User,
        event_type: EventType,
    ) -> bool:
        """Dispatches label.added or label.removed events."""
        actor_name = BaseEventDispatcher.get_user_display_name(actor, True)
        ticket_key = await BaseEventDispatcher.resolve_ticket_key(ticket)
        action = "added to" if event_type == EventType.LABEL_ADDED else "removed from"
        formatted_label = string.capwords(label.name)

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
            title=f"Label {formatted_label} {action} {ticket_key}",
            body=f"{actor_name} {event_type.value.split('.')[-1]} label '{formatted_label}' on {ticket_key}.",
        )

        return await IntegrationClient.push_event(
            event_type=event_type,
            team_id=ticket.project.team_id,
            project_id=ticket.project_id,
            user_id=actor.id,
            recipient_ids=[],
            payload=payload.model_dump(mode="json"),
        )
