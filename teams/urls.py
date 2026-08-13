from django.urls import path

from teams.views import SingleTeamView, TeamsView

urlpatterns = [
    path("", TeamsView.as_view(), name="teams"),
    path("<uuid:team_id>", SingleTeamView.as_view(), name="team_detail"),
]
