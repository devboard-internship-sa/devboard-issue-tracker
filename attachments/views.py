import uuid

from asgiref.sync import sync_to_async
from django.http import HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.serializers import (
    BulkDownloadUrlRequestSerializer,
    DownloadUrlRequestSerializer,
    FileDownloadUrlSerializer,
    FileListQuerySerializer,
    FileListResponseSerializer,
    FileReadSerializer,
    FileUploadRequestSerializer,
    UploadUrlResponseSerializer,
)
from attachments.services import EntityAttachmentService
from shared.async_views import AsyncAPIView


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

        response_data, status_code = await EntityAttachmentService.request_upload_url(
            user=request.user,
            validated_data=serializer.validated_data,
        )
        return Response(response_data, status=status_code)


class AttachmentConfirmUploadProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: FileReadSerializer},
    )
    async def post(self, request, file_id: uuid.UUID):
        """Confirm direct client upload completion and register attachment locally."""
        response_data, status_code = await EntityAttachmentService.confirm_upload(
            user=request.user,
            file_id=file_id,
        )
        return Response(response_data, status=status_code)


class ListAttachmentsProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[FileListQuerySerializer],
        responses={200: FileListResponseSerializer},
    )
    async def get(self, request):
        """Retrieve all file records filtered by entity, status, and uploader."""
        serializer = FileListQuerySerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await EntityAttachmentService.list_attachments(
            user=request.user,
            query_params=serializer.validated_data,
        )
        return Response(response_data, status=status_code)


class AttachmentProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: FileReadSerializer},
    )
    async def get(self, request, file_id: uuid.UUID):
        """Retrieve database metadata for a file record."""
        response_data, status_code = await EntityAttachmentService.get_file_data(
            user=request.user,
            file_id=file_id,
        )
        return Response(response_data, status=status_code)

    @extend_schema(responses={204: None, 404: None, 502: None})
    async def delete(self, request, file_id: uuid.UUID):
        """Delete a file from storage first, then remove its database metadata."""
        response_data, status_code = await EntityAttachmentService.delete_file(
            user=request.user, file_id=file_id
        )
        if status_code == status.HTTP_204_NO_CONTENT:
            return Response(status=status.HTTP_204_NO_CONTENT)

        return Response(response_data, status=status_code)


class DownloadAttachmentProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[DownloadUrlRequestSerializer], responses={307: None, 404: None}
    )
    async def get(self, request, file_id: uuid.UUID):
        """Redirect client to a presigned GET URL to view or download the file."""
        serializer = DownloadUrlRequestSerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        result, status_code = await EntityAttachmentService.get_download_url(
            user=request.user,
            file_id=file_id,
            query_param=serializer.validated_data,
        )

        if status_code == status.HTTP_307_TEMPORARY_REDIRECT and isinstance(
            result, str
        ):
            return HttpResponseRedirect(
                redirect_to=result, status=status.HTTP_307_TEMPORARY_REDIRECT
            )

        return Response(result, status=status_code)


class BulkDownloadUrlsProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=BulkDownloadUrlRequestSerializer,
        responses={200: FileDownloadUrlSerializer(many=True)},
    )
    async def post(self, request):
        """Generate presigned URLs for multiple files in a single call."""
        serializer = BulkDownloadUrlRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await EntityAttachmentService.bulk_download_url(
            user=request.user,
            validated_data=serializer.validated_data,
        )
        return Response(response_data, status=status_code)
