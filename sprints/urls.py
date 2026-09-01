from django.urls import path

from sprints.views import SprintCompleteView, SprintStartView, SprintsView

urlpatterns = [
    path("<uuid:sprint_id>/", SprintsView.as_view(), name="sprints"),
    path("<uuid:sprint_id>/start/", SprintStartView.as_view(), name="start_sprint"),
    path(
        "<uuid:sprint_id>/complete/",
        SprintCompleteView.as_view(),
        name="complete_sprint",
    ),
]
