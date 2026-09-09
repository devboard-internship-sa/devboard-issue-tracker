import uuid
from typing import List

from integrations.schemas import (
    CommentMentionPayload,
    EventType,
)


class CommentEventDispatcher:
    @staticmethod
    async def dispatch_comment_mention(
        cls,
        project_id: uuid.UUID | str,
        author_id: uuid.UUID | str,
        author_name: str,
        recipient_ids: List[uuid.UUID | str],
        ticket_id: uuid.UUID | str,
        ticket_key: str,
        ticket_title: str,
        comment_id: uuid.UUID | str,
        comment_content: str,
    ) -> bool:
        """Constructs and dispatches the comment.mentioned event."""
        if not recipient_ids:
            return False

        payload = CommentMentionPayload(
            ticket_id=str(ticket_id),
            ticket_key=ticket_key,
            ticket_title=ticket_title,
            comment_id=str(comment_id),
            comment_content=comment_content,
            author_id=str(author_id),
            author_name=author_name,
            title=f"New Mention in {ticket_key}",
            body=f"{author_name} mentioned you in a comment on {ticket_key}.",
        )

        return await cls.push_event(
            event_type=EventType.COMMENT_MENTIONED,
            project_id=project_id,
            user_id=author_id,
            recipient_ids=recipient_ids,
            payload=payload.model_dump(mode="json"),
        )
