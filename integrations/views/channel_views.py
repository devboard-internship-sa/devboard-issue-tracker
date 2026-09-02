from asgiref.sync import sync_to_async
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from devboard_issue_tracker.config import settings
from integrations.serializers.channel_serializers import (
    ChannelConfigCreateSerializer,
    ChannelConfigResponseSerializer,
    ChannelConfigUpdateSerializer,
)
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import CanDeleteProject, CanEditProject
from shared.repositories.project_repository import ProjectRepository
from shared.services.service_client import ServiceClient


class ChannelListProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanEditProject]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="is_active",
                type=bool,
                required=False,
                description="Filter by active status",
            ),
        ],
        responses={200: ChannelConfigResponseSerializer(many=True)},
    )
    async def get(self, request, project_id):
        """Lists notification channels for a project, optionally filtered by is_active."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.get(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/channels",
            params=request.query_params.dict(),
            headers=internal_headers,
        )

        return Response(data, status=status_code)

    @extend_schema(
        request=ChannelConfigCreateSerializer,
        responses={201: ChannelConfigResponseSerializer},
    )
    async def post(self, request, project_id):
        """Register a new Slack/Discord channel configuration."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ChannelConfigCreateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/channels",
            data=serializer.validated_data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)


class ChannelDetailProxyView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), CanDeleteProject()]
        return [IsAuthenticated(), CanEditProject()]

    @extend_schema(
        request=ChannelConfigUpdateSerializer,
        responses={200: ChannelConfigResponseSerializer},
    )
    async def put(self, request, project_id, channel_id):
        """Updates channel configuration with tenant ownership verification."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ChannelConfigUpdateSerializer(data=request.data, partial=True)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.put(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/channels/{channel_id}",
            data=serializer.validated_data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, project_id, channel_id):
        """Removes a channel configuration with tenant ownership verification."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.delete(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/channels/{channel_id}",
            headers=internal_headers,
        )
        if status_code == status.HTTP_204_NO_CONTENT:
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response(data, status=status_code)
