from django.urls import path

from attachments.views import (
    AttachmentConfirmUploadProxyView,
    AttachmentProxyView,
    AttachmentUploadProxyView,
    BulkDownloadUrlsProxyView,
    DownloadAttachmentProxyView,
    ListAttachmentsProxyView,
)

urlpatterns = [
    path(
        "",
        ListAttachmentsProxyView.as_view(),
        name="list-attachments",
    ),
    path(
        "upload-url/",
        AttachmentUploadProxyView.as_view(),
        name="attachments-upload-url",
    ),
    path(
        "download-urls/",
        BulkDownloadUrlsProxyView.as_view(),
        name="download-attachments-urls",
    ),
    path(
        "<uuid:file_id>/",
        AttachmentProxyView.as_view(),
        name="get-attachments",
    ),
    path(
        "<uuid:file_id>/confirm/",
        AttachmentConfirmUploadProxyView.as_view(),
        name="attachments-confirm-upload",
    ),
    path(
        "<uuid:file_id>/download/",
        DownloadAttachmentProxyView.as_view(),
        name="download-attachment",
    ),
]
