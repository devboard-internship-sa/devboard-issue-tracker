from django.urls import path

from integrations.views.channel_views import (
    ChannelDetailProxyView,
    ChannelListProxyView,
)
from integrations.views.inbound_webhook_views import (
    InboundWebhookProxyView,
    InboundWebhooksListProxyView,
)
from integrations.views.notification_views import (
    UserNotificationListProxyView,
    UserNotificationMarkAllReadProxyView,
    UserNotificationMarkReadProxyView,
    UserNotificationProxyView,
    UserNotificationUnreadCountProxyView,
)

urlpatterns = [
    # --- Channels config ---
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
    # --- User notifications ---
    path(
        "users/<uuid:user_id>/notifications/",
        UserNotificationListProxyView.as_view(),
        name="user-notification-list",
    ),
    path(
        "users/<uuid:user_id>/notifications/unread-count/",
        UserNotificationUnreadCountProxyView.as_view(),
        name="user-notification-unread-count",
    ),
    path(
        "users/<uuid:user_id>/notifications/<uuid:notification_id>/read/",
        UserNotificationMarkReadProxyView.as_view(),
        name="user-notification-mark-read",
    ),
    path(
        "users/<uuid:user_id>/notifications/read-all/",
        UserNotificationMarkAllReadProxyView.as_view(),
        name="user-notification-mark-all-read",
    ),
    path(
        "users/<uuid:user_id>/notifications/<uuid:notification_id>/",
        UserNotificationProxyView.as_view(),
        name="user-notification-detail",
    ),
    # --- Inbound Webhooks ---
    path(
        "projects/<uuid:project_id>/webhooks/inbound/",
        InboundWebhooksListProxyView.as_view(),
        name="project-inbound-webhook-list-create",
    ),
    path(
        "projects/<uuid:project_id>/webhooks/inbound/<uuid:webhook_id>/",
        InboundWebhookProxyView.as_view(),
        name="project-inbound-webhook",
    ),
]
