from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from devboard_issue_tracker.config import settings
from integrations.serializers.inbound_webhook_serializers import (
    InboundWebhookCreateSerializer,
    InboundWebhookResponseSerializer,
    InboundWebhookUpdateSerializer,
    PaginatedInboundWebhookSerializer,
)
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanDeleteProject,
    CanEditProject,
)
from shared.repositories.project_repository import ProjectRepository
from shared.serializers.pagination import PaginationQuerySerializer
from shared.services.service_client import ServiceClient


class InboundWebhooksListProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanEditProject]

    @extend_schema(
        request=InboundWebhookCreateSerializer,
        responses={201: InboundWebhookResponseSerializer},
    )
    async def post(self, request, project_id):
        """Create a new inbound webhook integration and generate a secret token."""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = InboundWebhookCreateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data.copy()
        validated_data["team_id"] = str(project.team_id)
        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound",
            data=validated_data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedInboundWebhookSerializer},
    )
    async def get(self, request, project_id):
        """List all inbound webhook configurations for a project."""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound",
            headers=internal_headers,
        )
        return Response(data, status=status_code)


class InboundWebhookProxyView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), CanDeleteProject()]
        return [IsAuthenticated(), CanEditProject()]

    @extend_schema(
        responses={200: InboundWebhookResponseSerializer},
    )
    async def get(self, request, project_id, webhook_id):
        """Get details of a specific inbound webhook configuration."""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound/{webhook_id}",
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        request=InboundWebhookUpdateSerializer,
        responses={200: InboundWebhookResponseSerializer},
    )
    async def put(self, request, project_id, webhook_id):
        """Update active status or rotate secret token."""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = InboundWebhookUpdateSerializer(data=request.data, partial=True)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.put(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound/{webhook_id}",
            data=serializer.validated_data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, project_id, webhook_id):
        """Delete an inbound webhook configuration."""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.delete(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound/{webhook_id}",
            headers=internal_headers,
        )
        if status_code == status.HTTP_204_NO_CONTENT:
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response(data, status=status_code)
