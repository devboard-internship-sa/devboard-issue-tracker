import uuid
from typing import List, Optional

from comments.models import Comment
from integrations.client import IntegrationClient
from integrations.dispatchers import BaseEventDispatcher
from integrations.schemas import (
    CommentPayload,
    EventType,
)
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

        ticket_key = await BaseEventDispatcher.resolve_ticket_key(ticket)
        author_name = BaseEventDispatcher.get_user_display_name(author, True)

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
            created_at=comment.created_at,
            updated_at=comment.updated_at,
            title=title,
            body=body,
        )

        return await IntegrationClient.push_event(
            event_type=event_type,
            project_id=ticket.project_id,
            team_id=ticket.project.team_id,
            user_id=author.id,
            recipient_ids=recipient_ids,
            payload=payload.model_dump(mode="json"),
        )
