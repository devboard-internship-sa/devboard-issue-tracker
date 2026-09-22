from django.urls import path

from analytics.views import SprintVelocityReportProxyView

urlpatterns = [
    path(
        "projects/<uuid:project_id>/reports/velocity/",
        SprintVelocityReportProxyView.as_view(),
        name="project-sprint-velocity-report",
    ),
]
