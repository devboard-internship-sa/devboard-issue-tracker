import uuid

import pytest

from conftest import auth_headers
from teams.models import TeamRole


@pytest.mark.django_db(transaction=True)
class TestProjectsList:
    async def test_list_projects_authenticated(
        self, client, user, token, make_team, make_project
    ):
        team = await make_team(user)
        await make_project(team, user)

        resp = await client.get("/api/projects/", **auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] >= 1

    async def test_list_projects_empty(self, client, user, token):
        resp = await client.get("/api/projects/", **auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_list_projects_unauthenticated(self, client):
        resp = await client.get("/api/projects/")
        assert resp.status_code == 403

    async def test_list_projects_pagination(
        self, client, user, token, make_team, make_project
    ):
        team = await make_team(user)
        for i in range(3):
            await make_project(team, user, name=f"Project {i}", key=f"P{i}")

        resp = await client.get(
            "/api/projects/?limit=2&offset=0", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) <= 2
        assert data["limit"] == 2


@pytest.mark.django_db(transaction=True)
class TestProjectCreate:
    async def test_create_project(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.post(
            f"/api/teams/{team.id}/projects/",
            {"name": "New Project", "key": "NP"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "New Project"

    async def test_create_project_missing_fields(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.post(
            f"/api/teams/{team.id}/projects/",
            {},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_project_unauthenticated(self, client, user, make_team):
        team = await make_team(user)
        resp = await client.post(
            f"/api/teams/{team.id}/projects/",
            {"name": "New Project", "key": "NP"},
            content_type="application/json",
        )
        assert resp.status_code == 403

    async def test_create_project_team_not_found(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.post(
            f"/api/teams/{uuid.uuid4()}/projects/",
            {"name": "New Project", "key": "NP"},
            content_type="application/json",
            **auth_headers(token),
        )
        # CanCreateProject permission denies access before view runs
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestProjectDetail:
    async def test_get_project(self, client, user, token, make_team, make_project):
        team = await make_team(user)
        project = await make_project(team, user)

        resp = await client.get(f"/api/projects/{project.id}/", **auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["name"] == project.name

    async def test_get_project_not_found(
        self, client, user, token, make_team, make_project
    ):
        team = await make_team(user)
        await make_project(team, user)

        resp = await client.get(f"/api/projects/{uuid.uuid4()}/", **auth_headers(token))
        # CanViewProject permission denies access before view runs
        assert resp.status_code == 403

    async def test_get_project_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/")
        assert resp.status_code == 403

    async def test_update_project(self, client, user, token, make_team, make_project):
        team = await make_team(user)
        project = await make_project(team, user)

        resp = await client.put(
            f"/api/projects/{project.id}/",
            {"name": "Updated Project"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Project"


@pytest.mark.django_db(transaction=True)
class TestProjectMembers:
    async def test_list_project_members(
        self, client, user, token, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/members/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 1

    async def test_list_project_members_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/members/")
        assert resp.status_code == 403

    async def test_list_projects_in_team(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        await make_project(team, user)

        resp = await client.get(
            f"/api/teams/{team.id}/projects/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    async def test_list_projects_in_team_empty(
        self, client, user, token, make_team, make_membership
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)

        resp = await client.get(
            f"/api/teams/{team.id}/projects/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0


@pytest.mark.django_db(transaction=True)
class TestProjectInvalidPagination:
    async def test_list_projects_invalid_limit(self, client, user, token):
        resp = await client.get("/api/projects/?limit=0", **auth_headers(token))
        assert resp.status_code == 400

    async def test_list_projects_limit_exceeds_max(self, client, user, token):
        resp = await client.get("/api/projects/?limit=999", **auth_headers(token))
        assert resp.status_code == 400
