from django.urls import path

from chat.views import ChatProxyView

urlpatterns = [
    path(
        "projects/<uuid:project_id>/chat/",
        ChatProxyView.as_view(),
        name="project-chat",
    ),
]
