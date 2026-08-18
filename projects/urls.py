from django.urls import path

from projects.views import (
    MembersView,
    ProjectMemberView,
    ProjectsView,
    ProjectTransferOwnershipView,
    SingleProjectView,
)

urlpatterns = [
    path("", ProjectsView.as_view(), name="projects"),
    path("<uuid:project_id>", SingleProjectView.as_view(), name="project_detail"),
    path(
        "<uuid:project_id>/members",
        MembersView.as_view(),
        name="project_members",
    ),
    path(
        "<uuid:project_id>/members/<uuid:user_id>",
        ProjectMemberView.as_view(),
        name="project_member",
    ),
    path(
        "<uuid:project_id>/transfer-ownership",
        ProjectTransferOwnershipView.as_view(),
        name="project_transfer_ownership",
    ),
]
