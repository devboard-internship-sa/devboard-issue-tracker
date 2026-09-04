import uuid
from typing import List

from django.utils import timezone

from attachments.models import EntityType
from comments.models import Comment
from shared.repositories.registry import register_repository
from users.models import User


@register_repository(EntityType.COMMENT)
class CommentRepository:
    @staticmethod
    async def get_by_id(comment_id: str | uuid.UUID) -> Comment | None:
        """Fetches an active (non-deleted) comment by its ID."""
        return (
            await Comment.objects.filter(pk=comment_id, deleted_at__isnull=True)
            .select_related("author")
            .afirst()
        )

    @staticmethod
    async def create(ticket_id: str | uuid.UUID, author: User, content: str) -> Comment:
        return await Comment.objects.acreate(
            ticket_id=ticket_id, author=author, content=content
        )

    @staticmethod
    async def list_comments_by_ticket(ticket_id: str | uuid.UUID) -> List[Comment]:
        """Fetches the comments on a ticket"""
        queryset = Comment.objects.filter(
            ticket_id=ticket_id, deleted_at__isnull=True
        ).select_related("author")

        return [comment async for comment in queryset]

    @staticmethod
    async def soft_delete(comment_id: str | uuid.UUID) -> bool:
        updated_count = await Comment.objects.filter(
            pk=comment_id, deleted_at__isnull=True
        ).aupdate(deleted_at=timezone.now())
        return updated_count > 0
