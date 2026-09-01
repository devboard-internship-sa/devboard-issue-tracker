from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from devboard_issue_tracker.config import settings
from integrations.serializers.notification_serializers import (
    MarkAllReadResponseSerializer,
    NotificationResponseSerializer,
    UnreadCountResponseSerializer,
)
from shared.async_views import AsyncAPIView
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient


class UserNotificationListProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="is_read",
                type=bool,
                required=False,
                location=OpenApiParameter.QUERY,
                description="Filter by read status",
            ),
        ],
        responses={200: NotificationResponseSerializer(many=True)},
    )
    async def get(self, request, user_id):
        """Retrieve user notifications with optional is_read filtering."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User does not exist or is inactive"},
                status=status.HTTP_404_NOT_FOUND,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.get(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications",
            params=request.query_params.dict(),
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class UserNotificationUnreadCountProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UnreadCountResponseSerializer},
    )
    async def get(self, request, user_id):
        """Fetch the unread notification count for the specified user."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User does not exist or is inactive"},
                status=status.HTTP_404_NOT_FOUND,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.get(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications/unread-count",
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class UserNotificationMarkReadProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: NotificationResponseSerializer},
    )
    async def put(self, request, user_id, notification_id):
        """Marks an individual notification as read."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User does not exist or is inactive"},
                status=status.HTTP_404_NOT_FOUND,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.put(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications/{notification_id}/read",
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class UserNotificationMarkAllReadProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: MarkAllReadResponseSerializer},
    )
    async def put(self, request, user_id, notification_id):
        """Marks all unread notifications as read for a user in bulk."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User does not exist or is inactive"},
                status=status.HTTP_404_NOT_FOUND,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.put(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications/read-all",
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class UserNotificationProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, user_id, notification_id):
        """Delete a user notification by ID."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User does not exist or is inactive"},
                status=status.HTTP_404_NOT_FOUND,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.delete(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications/{notification_id}",
            headers=internal_headers,
        )
        if status_code == status.HTTP_204_NO_CONTENT:
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response(data, status=status_code)
