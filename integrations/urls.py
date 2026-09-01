from django.urls import path

from integrations.views.channel_views import (
    ChannelDetailProxyView,
    ChannelListProxyView,
)

urlpatterns = [
    path(
        "projects/<uuid:project_id>/channels/",
        ChannelListProxyView.as_view(),
        name="project-channel-list-create",
    ),
    path(
        "projects/<uuid:project_id>/channels/<uuid:channel_id>/",
        ChannelDetailProxyView.as_view(),
        name="project-channel-detail",
    ),
]
