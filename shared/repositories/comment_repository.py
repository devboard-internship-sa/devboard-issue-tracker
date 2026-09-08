import uuid
from typing import List, Tuple

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from attachments.models import EntityAttachment, EntityType
from comments.models import Comment
from shared.repositories.attachment_repository import with_entity_attachments
from shared.repositories.registry import register_repository
from shared.repositories.user_repository import get_user_with_avatar_prefetch
from users.models import User


@register_repository(EntityType.COMMENT)
class CommentRepository:
    @staticmethod
    async def get_by_id(comment_id: str | uuid.UUID) -> Comment | None:
        """Fetches an active (non-deleted) comment by its ID with author profile_picture."""
        qs = with_entity_attachments(
            Comment.objects.filter(pk=comment_id, deleted_at__isnull=True),
            entity_type=EntityType.COMMENT,
        ).prefetch_related(get_user_with_avatar_prefetch("author"))

        return await qs.afirst()

    @staticmethod
    async def create(ticket_id: str | uuid.UUID, author: User, content: str) -> Comment:
        """Creates a comment and returns it populated with the author's profile_picture."""
        comment = await Comment.objects.acreate(
            ticket_id=ticket_id, author=author, content=content
        )
        return await CommentRepository.get_by_id(comment.id)

    @staticmethod
    async def list_comments_by_ticket(ticket_id: str | uuid.UUID) -> List[Comment]:
        """Fetches active comments on a ticket with authors and profile pictures."""
        queryset = with_entity_attachments(
            Comment.objects.filter(ticket_id=ticket_id, deleted_at__isnull=True),
            entity_type=EntityType.COMMENT,
        ).prefetch_related(get_user_with_avatar_prefetch("author"))

        return [comment async for comment in queryset]

    @staticmethod
    async def soft_delete(comment_id: str | uuid.UUID) -> Tuple[bool, List[str]]:
        """
        Atomically soft-deletes a comment and hard-deletes its EntityAttachment rows.
        """

        @sync_to_async
        def _atomic_delete() -> Tuple[bool, List[str]]:
            with transaction.atomic():
                updated_count = Comment.objects.filter(
                    pk=comment_id, deleted_at__isnull=True
                ).update(deleted_at=timezone.now())

                if updated_count == 0:
                    return False, []

                file_ids = list(
                    EntityAttachment.objects.filter(
                        entity_type=EntityType.COMMENT, entity_id=comment_id
                    ).values_list("file_id", flat=True)
                )

                if file_ids:
                    EntityAttachment.objects.filter(
                        entity_type=EntityType.COMMENT,
                        entity_id=comment_id,
                    ).delete()

                return True, [str(fid) for fid in file_ids]

        return await _atomic_delete()
