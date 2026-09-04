from django.urls import path

from attachments.views import AttachmentUploadProxyView

urlpatterns = [
    path(
        "upload-url/",
        AttachmentUploadProxyView.as_view(),
        name="attachments-upload-url",
    )
]
