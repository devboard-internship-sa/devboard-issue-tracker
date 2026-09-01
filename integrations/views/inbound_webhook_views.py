from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from devboard_issue_tracker.config import settings
from integrations.serializers.inbound_webhook_serializers import (
    InboundWebhookCreateSerializer,
    InboundWebhookResponseSerializer,
    InboundWebhookUpdateSerializer,
)
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanEditProject,
)
from shared.repositories.project_repository import ProjectRepository
from shared.services.service_client import ServiceClient


class InboundWebhooksListProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanEditProject]

    @extend_schema(
        request=InboundWebhookCreateSerializer,
        responses={201: InboundWebhookResponseSerializer},
    )
    async def post(self, request, project_id):
        """Create a new inbound webhook integration and generate a secret token."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound",
            data=request.data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        responses={200: InboundWebhookResponseSerializer(many=True)},
    )
    async def get(self, request, project_id):
        """List all inbound webhook configurations for a project."""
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
            f"/api/projects/{project_id}/webhooks/inbound",
            headers=internal_headers,
        )
        return Response(data, status=status_code)


class InboundWebhookProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanEditProject]

    @extend_schema(
        responses={200: InboundWebhookResponseSerializer},
    )
    async def get(self, request, project_id, webhook_id):
        """Get details of a specific inbound webhook configuration."""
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
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.put(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/projects/{project_id}/webhooks/inbound/{webhook_id}",
            data=request.data,
            headers=internal_headers,
        )
        return Response(data, status=status_code)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, project_id, webhook_id):
        """Delete an inbound webhook configuration."""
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
            f"/api/projects/{project_id}/webhooks/inbound/{webhook_id}",
            headers=internal_headers,
        )
        if status_code == status.HTTP_204_NO_CONTENT:
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response(data, status=status_code)
