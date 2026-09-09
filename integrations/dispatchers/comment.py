import uuid
from typing import List, Optional

from comments.models import Comment
from integrations.client import IntegrationClient
from integrations.schemas import (
    CommentPayload,
    EventType,
)
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket
from users.models import User


class CommentEventDispatcher:
    @staticmethod
    async def dispatch_comment_event(
        ticket: Ticket,
        author: User,
        comment: Comment,
        event_type: EventType,
        recipient_ids: Optional[List[uuid.UUID | str]] = None,
    ) -> bool:
        """Dispatches comment.created or comment.mentioned events."""
        if event_type == EventType.COMMENT_MENTIONED and not recipient_ids:
            return False

        ticket_key = await TicketRepository.get_ticket_key(ticket.id)
        author_name = (
            f"{author.first_name} {author.last_name}".strip() or author.username
        )

        if event_type == EventType.COMMENT_MENTIONED:
            title = f"New mention in {ticket_key}"
            body = f"{author_name} mentioned you in a comment on {ticket_key}."
        else:
            title = f"New comment on {ticket_key}"
            body = f"{author_name} commented on {ticket_key}."

        payload = CommentPayload(
            ticket_id=str(ticket.id),
            ticket_key=ticket_key,
            ticket_title=ticket.title,
            comment_id=str(comment.id),
            comment_content=comment.content,
            author_id=str(author.id),
            author_name=author_name,
            title=title,
            body=body,
        )

        return await IntegrationClient.push_event(
            event_type=EventType.COMMENT_MENTIONED,
            project_id=ticket.project_id,
            user_id=author.id,
            recipient_ids=recipient_ids,
            payload=payload.model_dump(mode="json"),
        )
