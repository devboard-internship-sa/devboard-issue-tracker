from django.urls import path

from projects.views import ProjectMembersView, ProjectsView, SingleProjectView

urlpatterns = [
    path("", ProjectsView.as_view(), name="projects"),
    path("<uuid:project_id>", SingleProjectView.as_view(), name="project_detail"),
    path(
        "<uuid:project_id>/members",
        ProjectMembersView.as_view(),
        name="project_members",
    ),
]
