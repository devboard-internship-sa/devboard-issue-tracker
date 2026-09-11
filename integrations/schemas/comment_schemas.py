from datetime import datetime

from pydantic import BaseModel


class CommentPayload(BaseModel):
    """Payload for comment lifecycle events (created, mentioned)."""

    ticket_id: str
    ticket_key: str
    ticket_title: str
    comment_id: str
    comment_content: str
    author_id: str
    author_name: str
    title: str
    body: str
    created_at: datetime
    updated_at: datetime

