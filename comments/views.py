from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.services import EntityAttachmentService
from comments.serializers import CommentCreateUpdateSerializer, CommentListSerializer
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanCreateComment,
    CanModerateComments,
    CanViewProject,
)
from shared.repositories.comment_repository import CommentRepository
from shared.repositories.ticket_repository import TicketRepository


class TicketCommentsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["GET"]:
            permission_classes = [IsAuthenticated, CanViewProject]
        elif self.request.method in ["POST"]:
            permission_classes = [IsAuthenticated, CanCreateComment]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        request=CommentCreateUpdateSerializer, responses={201: CommentListSerializer}
    )
    async def post(self, request, ticket_id, format=None):
        """User adds a comment to a ticket."""

        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not ticket:
            return Response(
                {"message": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = CommentCreateUpdateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            comment = await CommentRepository.create(
                ticket_id=ticket_id,
                author=request.user,
                content=serializer.validated_data["content"],
            )
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response({"message": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            CommentListSerializer(comment).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(responses={200: CommentListSerializer(many=True)})
    async def get(self, request, ticket_id, format=None):
        """List discussion comments on a ticket"""
        try:
            comments = await CommentRepository.list_comments_by_ticket(
                ticket_id=ticket_id
            )
        except ValidationError as e:
            return Response(e.message, status=status.HTTP_400_BAD_REQUEST)

        serializer = CommentListSerializer(comments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CommentsView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=CommentCreateUpdateSerializer,
        responses={200: CommentListSerializer},
    )
    async def put(self, request, comment_id, format=None):
        """Edit comment content"""
        comment = await CommentRepository.get_by_id(comment_id)
        if not comment:
            return Response(
                {"message": "Comment not found"}, status=status.HTTP_404_NOT_FOUND
            )

        has_mod_permission = await sync_to_async(CanModerateComments().has_permission)(
            request, self
        )

        if str(comment.author_id) != str(request.user.id) and not has_mod_permission:
            return Response(
                {"message": "You do not have permission to edit this comment"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = CommentCreateUpdateSerializer(
            comment, data=request.data, partial=True
        )

        if await sync_to_async(serializer.is_valid)():
            await sync_to_async(serializer.save)()
            return Response(
                CommentListSerializer(comment).data, status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, comment_id, format=None):
        """Soft-delete comment"""
        comment = await CommentRepository.get_by_id(comment_id)
        if not comment:
            return Response(
                {"message": "Comment not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        has_mod_permission = await sync_to_async(CanModerateComments().has_permission)(
            request, self
        )

        if str(comment.author_id) != str(request.user.id) and not has_mod_permission:
            return Response(
                {"message": "You do not have permission to delete this comment"},
                status=status.HTTP_403_FORBIDDEN,
            )

        deleted, file_ids = await CommentRepository.soft_delete(comment_id=comment_id)

        if not deleted:
            return Response(
                {"message": "Could not delete the comment."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        await EntityAttachmentService.bulk_delete_files(file_ids)

        return Response(status=status.HTTP_204_NO_CONTENT)
