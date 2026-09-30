from django.urls import path

from analytics.views import (
    ChatProxyView,
    ProjectActivityFeedProxyView,
    ProjectActivityReportProxyView,
    ProjectBurndownReportProxyView,
    ProjectMembersInternalView,
    ProjectSummaryProxyView,
    SprintVelocityReportProxyView,
    TicketActivityFeedProxyView,
)

urlpatterns = [
    # Reports
    path(
        "projects/<uuid:project_id>/reports/velocity/",
        SprintVelocityReportProxyView.as_view(),
        name="project-sprint-velocity-report",
    ),
    path(
        "projects/<uuid:project_id>/reports/summary/",
        ProjectSummaryProxyView.as_view(),
        name="project-summary-report",
    ),
    path(
        "projects/<uuid:project_id>/reports/activity/",
        ProjectActivityReportProxyView.as_view(),
        name="project-activity-report",
    ),
    path(
        "projects/<uuid:project_id>/reports/burndown/",
        ProjectBurndownReportProxyView.as_view(),
        name="project-sprint-burndown-report",
    ),
    # Activity Feeds
    path(
        "projects/<uuid:project_id>/analytics/",
        ProjectActivityFeedProxyView.as_view(),
        name="project-activity-feed",
    ),
    path(
        "tickets/<uuid:ticket_id>/analytics/",
        TicketActivityFeedProxyView.as_view(),
        name="ticket-activity-feed",
    ),
    # Chat
    path(
        "projects/<uuid:project_id>/chat/",
        ChatProxyView.as_view(),
        name="project-chat",
    ),
    # Internal
    path(
        "projects/<uuid:project_id>/members/internal/",
        ProjectMembersInternalView.as_view(),
        name="project-members-internal",
    ),
]
