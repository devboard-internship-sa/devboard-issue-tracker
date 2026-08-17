from django.urls import path

from teams.views import (
    MembersView,
    SingleTeamView,
    TeamMemberView,
    TeamsView,
    TransferOwnershipView,
)
from projects.views import SingleProjectView

urlpatterns = [
    path("", TeamsView.as_view(), name="teams"),
    path("<uuid:team_id>", SingleTeamView.as_view(), name="team_detail"),
    path("<uuid:team_id>/members", MembersView.as_view(), name="team_members"),
    path(
        "<uuid:team_id>/members/<uuid:user_id>",
        TeamMemberView.as_view(),
        name="team_member",
    ),
    path(
        "<uuid:team_id>/transfer-ownership",
        TransferOwnershipView.as_view(),
        name="transfer_ownership",
    ),
    path("<uuid:team_id>/projects", SingleProjectView.as_view(), name="projects"),
]
