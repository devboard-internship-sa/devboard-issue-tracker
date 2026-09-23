import uuid

import pytest

from conftest import auth_headers
from teams.models import TeamRole


@pytest.mark.django_db(transaction=True)
class TestTeamsList:
    async def test_list_teams_authenticated(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.get("/api/teams/", **auth_headers(token))

        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1

    async def test_list_teams_unauthenticated(self, client):
        resp = await client.get("/api/teams/")
        assert resp.status_code == 403

    async def test_list_teams_empty(self, client, user, token):
        resp = await client.get("/api/teams/", **auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_list_teams_pagination(
        self, client, user, token, make_team, make_membership
    ):
        for i in range(5):
            t = await make_team(user, name=f"Team {i}")
            await make_membership(t, user)

        resp = await client.get("/api/teams/?limit=2&offset=0", **auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) <= 2
        assert data["limit"] == 2
        assert data["offset"] == 0

    async def test_list_teams_invalid_limit(self, client, user, token):
        resp = await client.get("/api/teams/?limit=0", **auth_headers(token))
        assert resp.status_code == 400

    async def test_list_teams_limit_exceeds_max(self, client, user, token):
        resp = await client.get("/api/teams/?limit=999", **auth_headers(token))
        assert resp.status_code == 400


@pytest.mark.django_db(transaction=True)
class TestTeamCreate:
    async def test_create_team(self, client, user, token):
        resp = await client.post(
            "/api/teams/",
            {"name": "New Team"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "New Team"

    async def test_create_team_missing_name(self, client, user, token):
        resp = await client.post(
            "/api/teams/",
            {},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_team_blank_name(self, client, user, token):
        resp = await client.post(
            "/api/teams/",
            {"name": ""},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_team_unauthenticated(self, client):
        resp = await client.post(
            "/api/teams/",
            {"name": "New Team"},
            content_type="application/json",
        )
        assert resp.status_code == 403

    async def test_create_team_returns_id_and_name(self, client, user, token):
        resp = await client.post(
            "/api/teams/",
            {"name": "Named Team"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert "id" in data
        assert data["name"] == "Named Team"


@pytest.mark.django_db(transaction=True)
class TestTeamDetail:
    async def test_get_team(self, client, user, token, make_team, make_membership):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.MEMBER)

        resp = await client.get(f"/api/teams/{team.id}/", **auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["name"] == team.name

    async def test_get_team_not_found(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.MEMBER)

        resp = await client.get(f"/api/teams/{uuid.uuid4()}/", **auth_headers(token))
        assert resp.status_code == 403

    async def test_get_team_no_membership(
        self, client, user, token, make_user, make_team
    ):
        other = await make_user()
        team = await make_team(other)
        resp = await client.get(f"/api/teams/{team.id}/", **auth_headers(token))
        assert resp.status_code == 403

    async def test_get_team_unauthenticated(self, client, user, make_team):
        team = await make_team(user)
        resp = await client.get(f"/api/teams/{team.id}/")
        assert resp.status_code == 403

    async def test_update_team(self, client, user, token, make_team, make_membership):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.put(
            f"/api/teams/{team.id}/",
            {"name": "Updated Name"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Name"

    async def test_update_team_forbidden_for_member(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.MEMBER)

        resp = await client.put(
            f"/api/teams/{team.id}/",
            {"name": "Attempted Update"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 403

    async def test_update_team_blank_name(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.put(
            f"/api/teams/{team.id}/",
            {"name": ""},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400


@pytest.mark.django_db(transaction=True)
class TestTeamMembers:
    async def test_list_members(self, client, user, token, make_team, make_membership):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.get(f"/api/teams/{team.id}/members/", **auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1

    async def test_list_members_team_not_found(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.get(
            f"/api/teams/{uuid.uuid4()}/members/", **auth_headers(token)
        )
        assert resp.status_code == 403

    async def test_list_members_unauthenticated(self, client, user, make_team):
        team = await make_team(user)
        resp = await client.get(f"/api/teams/{team.id}/members/")
        assert resp.status_code == 403

    async def test_list_members_pagination(
        self, client, user, token, make_user, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        for _ in range(3):
            m = await make_user()
            await make_membership(team, m)

        resp = await client.get(
            f"/api/teams/{team.id}/members/?limit=2&offset=0",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 4

    async def test_list_members_offset(
        self, client, user, token, make_user, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        for _ in range(2):
            m = await make_user()
            await make_membership(team, m)

        resp = await client.get(
            f"/api/teams/{team.id}/members/?limit=10&offset=2",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["total"] == 3

    async def test_list_members_no_permission(
        self, client, user, token, make_user, make_team
    ):
        other = await make_user()
        team = await make_team(other)
        resp = await client.get(f"/api/teams/{team.id}/members/", **auth_headers(token))
        assert resp.status_code == 403
