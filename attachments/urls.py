from django.urls import path

from attachments.views import (
    AttachmentConfirmUploadProxyView,
    AttachmentUploadProxyView,
)

urlpatterns = [
    path(
        "upload-url/",
        AttachmentUploadProxyView.as_view(),
        name="attachments-upload-url",
    ),
    path(
        "<uuid:file_id>/confirm/",
        AttachmentConfirmUploadProxyView.as_view(),
        name="attachments-confirm-upload",
    ),
]
