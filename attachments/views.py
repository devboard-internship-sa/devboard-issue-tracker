from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.serializers import (
    FileUploadRequestSerializer,
    UploadUrlResponseSerializer,
)
from devboard_issue_tracker.config import settings
from shared.async_views import AsyncAPIView
from shared.services.entity_access import AttachmentAction, assert_entity_access
from shared.services.service_client import ServiceClient


class AttachmentUploadProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=FileUploadRequestSerializer,
        responses={201: UploadUrlResponseSerializer},
    )
    async def post(self, request):
        """Validate upload request, create pending file entry and return presigned PUT URL."""
        serializer = FileUploadRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await assert_entity_access(
            user=request.user,
            entity_type=serializer.validated_data["entity_type"],
            entity_id=serializer.validated_data["entity_id"],
            action=AttachmentAction.UPLOAD,
        )
        data = serializer.data
        data["uploader_id"] = str(request.user.id)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_FILES_URL,
            "/api/files/upload-url",
            data=data,
            headers=internal_headers,
        )
        return Response(response_data, status=status_code)
