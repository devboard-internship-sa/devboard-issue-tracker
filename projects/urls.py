from django.urls import path

from labels.views import ProjectsLabelsView
from projects.views import (
    MembersView,
    ProjectMemberView,
    ProjectsView,
    ProjectTransferOwnershipView,
    SingleProjectView,
)
from sprints.views import ProjectsSprintsView
from tickets.views import (
    ProjectTicketsBacklogView,
    ProjectTicketsBoardView,
    ProjectTicketsView,
)

urlpatterns = [
    path("", ProjectsView.as_view(), name="projects"),
    path("<uuid:project_id>/", SingleProjectView.as_view(), name="project_detail"),
    path(
        "<uuid:project_id>/members/",
        MembersView.as_view(),
        name="project_members",
    ),
    path(
        "<uuid:project_id>/members/<uuid:user_id>/",
        ProjectMemberView.as_view(),
        name="project_member",
    ),
    path(
        "<uuid:project_id>/transfer-ownership/",
        ProjectTransferOwnershipView.as_view(),
        name="project_transfer_ownership",
    ),
    path(
        "<uuid:project_id>/labels/",
        ProjectsLabelsView.as_view(),
        name="project_labels",
    ),
    path(
        "<uuid:project_id>/sprints/",
        ProjectsSprintsView.as_view(),
        name="project_sprints",
    ),
    path(
        "<uuid:project_id>/tickets/",
        ProjectTicketsView.as_view(),
        name="project_tickets",
    ),
    path(
        "<uuid:project_id>/backlog/",
        ProjectTicketsBacklogView.as_view(),
        name="project_tickets_backlog",
    ),
    path(
        "<uuid:project_id>/board/",
        ProjectTicketsBoardView.as_view(),
        name="project_tickets_board",
    ),
]
