from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from comments.serializers import (
    CommentCreateUpdateSerializer,
    CommentListSerializer,
    PaginatedCommentListSerializer,
)
from comments.services import CommentService
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanCreateComment,
    CanViewProject,
)
from shared.repositories.comment_repository import CommentRepository
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer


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
        try:
            comment = await CommentService.create_comment(
                ticket_id=ticket_id,
                author=request.user,
                data=request.data,
            )
        except NotFound as e:
            return Response(e.detail, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({"message": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            CommentListSerializer(comment).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedCommentListSerializer},
    )
    async def get(self, request, ticket_id, format=None):
        """List discussion comments on a ticket."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        try:
            comments, total = await CommentRepository.list_comments_by_ticket(
                ticket_id=ticket_id, limit=limit, offset=offset
            )
        except ValidationError as e:
            return Response(e.message, status=status.HTTP_400_BAD_REQUEST)

        serializer = PaginatedCommentListSerializer(
            PaginatedResult(items=comments, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class CommentsView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=CommentCreateUpdateSerializer,
        responses={200: CommentListSerializer},
    )
    async def put(self, request, comment_id, format=None):
        """Edit comment content"""
        try:
            comment = await CommentService.update_comment(
                comment_id=comment_id,
                user=request.user,
                data=request.data,
                view=self,
            )
        except NotFound as e:
            return Response(e.detail, status=status.HTTP_404_NOT_FOUND)
        except PermissionDenied as e:
            return Response(e.detail, status=status.HTTP_403_FORBIDDEN)
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        return Response(CommentListSerializer(comment).data, status=status.HTTP_200_OK)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, comment_id, format=None):
        """Soft-delete comment"""
        try:
            await CommentService.soft_delete_comment(
                comment_id=comment_id,
                user=request.user,
                view=self,
            )
        except NotFound as e:
            return Response(e.detail, status=status.HTTP_404_NOT_FOUND)
        except PermissionDenied as e:
            return Response(e.detail, status=status.HTTP_403_FORBIDDEN)
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        return Response(status=status.HTTP_204_NO_CONTENT)
