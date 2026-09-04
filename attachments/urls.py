from django.urls import path

from attachments.views import (
    AttachmentConfirmUploadProxyView,
    AttachmentUploadProxyView,
    AttachmentProxyView,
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
        "<uuid:file_id>/",
        AttachmentProxyView.as_view(),
        name="get-attachments",
    ),
    path(
        "<uuid:file_id>/confirm/",
        AttachmentConfirmUploadProxyView.as_view(),
        name="attachments-confirm-upload",
    ),
]
