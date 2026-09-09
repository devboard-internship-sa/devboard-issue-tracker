import uuid

from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from rest_framework.exceptions import NotFound, PermissionDenied

from attachments.services import EntityAttachmentService
from comments.models import Comment
from comments.serializers import CommentCreateUpdateSerializer
from comments.utils import extract_usernames
from integrations.integration_service import IntegrationEventService
from shared.permissions.project_permissions import CanModerateComments
from shared.repositories.comment_repository import CommentRepository
from shared.repositories.ticket_repository import TicketRepository
from shared.repositories.user_repository import UserRepository
from users.models import User


class CommentService:
    @staticmethod
    async def create_comment(
        ticket_id: str | uuid.UUID,
        author: User,
        data: dict,
    ) -> Comment:
        """Validates ticket existence, deserializes input and creates the comment."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not ticket:
            raise NotFound({"message": "Ticket not found."})

        serializer = CommentCreateUpdateSerializer(data=data)
        if not await sync_to_async(serializer.is_valid)():
            raise ValidationError(serializer.errors)

        comment = await CommentRepository.create(
            ticket_id=ticket_id,
            author=author,
            content=serializer.validated_data["content"],
        )

        mentioned_usernames = extract_usernames(comment.content, author.username)

        if mentioned_usernames:
            recipient_ids = await UserRepository.get_user_ids_by_usernames_from_project(
                mentioned_usernames, ticket.project_id
            )

            if recipient_ids:
                ticket_key = await TicketRepository.get_ticket_key(ticket.id)
                author_name = (
                    f"{author.first_name} {author.last_name}".strip() or author.username
                )

                await IntegrationEventService.dispatch_comment_mention(
                    project_id=ticket.project_id,
                    author_id=author.id,
                    author_name=author_name,
                    recipient_ids=recipient_ids,
                    ticket_id=ticket.id,
                    ticket_key=ticket_key,
                    ticket_title=ticket.title,
                    comment_id=comment.id,
                    comment_content=comment.content,
                )

        return comment

    @staticmethod
    async def update_comment(
        comment_id: str | uuid.UUID,
        user: User,
        data: dict,
        view,
    ) -> Comment:
        """Validates comment existence, checks edit permissions and updates content
        and notifies new mentions."""
        comment = await CommentRepository.get_by_id(comment_id)
        if not comment:
            raise NotFound({"message": "Comment not found"})

        has_mod_permission = await sync_to_async(CanModerateComments().has_permission)(
            view.request, view
        )

        if str(comment.author_id) != str(user.id) and not has_mod_permission:
            raise PermissionDenied(
                {"message": "You do not have permission to edit this comment"}
            )

        # Extract mentions before updating
        mentioned_usernames_before = extract_usernames(comment.content, user.username)

        serializer = CommentCreateUpdateSerializer(comment, data=data, partial=True)
        if not await sync_to_async(serializer.is_valid)():
            raise ValidationError(serializer.errors)

        new_content = serializer.validated_data.get("content", comment.content)

        await sync_to_async(serializer.save)()

        # Extract mentions after updating and dispatch events if new users are mentioned
        mentioned_usernames_after = extract_usernames(new_content, user.username)
        newly_mentioned = list(mentioned_usernames_after - mentioned_usernames_before)

        if newly_mentioned:
            ticket = await TicketRepository.get_by_id(comment.ticket_id, simple=True)
            if ticket:
                recipient_ids = (
                    await UserRepository.get_user_ids_by_usernames_from_project(
                        newly_mentioned, ticket.project_id
                    )
                )

                if recipient_ids:
                    ticket_key = await TicketRepository.get_ticket_key(ticket.id)
                    author_name = (
                        f"{user.first_name} {user.last_name}".strip() or user.username
                    )

                    await IntegrationEventService.dispatch_comment_mention(
                        project_id=ticket.project_id,
                        author_id=user.id,
                        author_name=author_name,
                        recipient_ids=recipient_ids,
                        ticket_id=ticket.id,
                        ticket_key=ticket_key,
                        ticket_title=ticket.title,
                        comment_id=comment.id,
                        comment_content=new_content,
                    )

        return comment

    @staticmethod
    async def soft_delete_comment(
        comment_id: str | uuid.UUID,
        user: User,
        view,
    ) -> None:
        """Validates existence, checks permissions, soft-deletes comment
        and removes remote attachments."""
        comment = await CommentRepository.get_by_id(comment_id)
        if not comment:
            raise NotFound({"message": "Comment not found"})

        has_mod_permission = await sync_to_async(CanModerateComments().has_permission)(
            view.request, view
        )

        if str(comment.author_id) != str(user.id) and not has_mod_permission:
            raise PermissionDenied(
                {"message": "You do not have permission to delete this comment"}
            )

        deleted, file_ids = await CommentRepository.soft_delete(comment_id=comment_id)
        if not deleted:
            raise ValidationError({"message": "Could not delete the comment."})

        await EntityAttachmentService.bulk_delete_files(file_ids)
