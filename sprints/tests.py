import uuid

import pytest

from conftest import auth_headers
from sprints.models import Sprint, SprintStatus
from teams.models import TeamRole


@pytest.fixture
def make_sprint(transactional_db):
    async def _make(project, name="Sprint 1", sprint_status=SprintStatus.PLANNED):
        return await Sprint.objects.acreate(
            project=project, name=name, status=sprint_status
        )

    return _make


@pytest.mark.django_db(transaction=True)
class TestSprintsList:
    async def test_list_sprints(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_sprint(project)

        resp = await client.get(
            f"/api/projects/{project.id}/sprints/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

    async def test_list_sprints_filter_by_status(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_sprint(
            project, name="Planned Sprint", sprint_status=SprintStatus.PLANNED
        )
        await make_sprint(
            project, name="Active Sprint", sprint_status=SprintStatus.ACTIVE
        )

        resp = await client.get(
            f"/api/projects/{project.id}/sprints/?status=active",
            **auth_headers(token),
        )
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["name"] == "Active Sprint"

    async def test_list_sprints_invalid_status(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/sprints/?status=invalid",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_list_sprints_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/sprints/")
        assert resp.status_code == 403

    async def test_list_sprints_empty(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/sprints/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_list_sprints_project_not_found(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{uuid.uuid4()}/sprints/", **auth_headers(token)
        )
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestSprintCreate:
    async def test_create_sprint(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/sprints/",
            {"name": "Sprint 1"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert "sprint_id" in resp.json()

    async def test_create_sprint_missing_name(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/sprints/",
            {},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_sprint_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.post(
            f"/api/projects/{project.id}/sprints/",
            {"name": "Sprint 1"},
            content_type="application/json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestSprintDetail:
    async def test_get_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project)

        resp = await client.get(f"/api/sprints/{sprint.id}/", **auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["name"] == "Sprint 1"

    async def test_get_sprint_not_found(self, client, user, token):
        resp = await client.get(f"/api/sprints/{uuid.uuid4()}/", **auth_headers(token))
        assert resp.status_code == 404

    async def test_update_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project)

        resp = await client.put(
            f"/api/sprints/{sprint.id}/",
            {"name": "Updated Sprint"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert "sprint_id" in resp.json()

    async def test_update_sprint_unauthenticated(
        self, client, user, make_team, make_project, make_sprint
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        sprint = await make_sprint(project)
        resp = await client.put(
            f"/api/sprints/{sprint.id}/",
            {"name": "X"},
            content_type="application/json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestSprintLifecycle:
    async def test_start_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project, sprint_status=SprintStatus.PLANNED)

        resp = await client.post(
            f"/api/sprints/{sprint.id}/start/", **auth_headers(token)
        )
        assert resp.status_code == 200

    async def test_start_already_active_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project, sprint_status=SprintStatus.ACTIVE)

        resp = await client.post(
            f"/api/sprints/{sprint.id}/start/", **auth_headers(token)
        )
        assert resp.status_code == 400

    async def test_complete_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project, sprint_status=SprintStatus.ACTIVE)

        resp = await client.post(
            f"/api/sprints/{sprint.id}/complete/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert "rolled_over_tickets_count" in resp.json()

    async def test_complete_planned_sprint(
        self, client, user, token, make_team, make_membership, make_project, make_sprint
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        sprint = await make_sprint(project, sprint_status=SprintStatus.PLANNED)

        resp = await client.post(
            f"/api/sprints/{sprint.id}/complete/", **auth_headers(token)
        )
        assert resp.status_code == 400
