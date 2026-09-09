from pydantic import BaseModel


class CommentMentionPayload(BaseModel):
    """Payload specific to comment.mentioned event."""

    ticket_id: str
    ticket_key: str
    ticket_title: str
    comment_id: str
    comment_content: str
    author_id: str
    author_name: str
    title: str
    body: str
