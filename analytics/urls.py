from django.urls import path

from analytics.views import (
    ProjectActivityReportProxyView,
    ProjectBurndownReportProxyView,
    ProjectSummaryProxyView,
    SprintVelocityReportProxyView,
)

urlpatterns = [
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
]
