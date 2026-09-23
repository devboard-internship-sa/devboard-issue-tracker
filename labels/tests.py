import uuid

import pytest

from conftest import auth_headers
from labels.models import Label
from teams.models import TeamRole


@pytest.fixture
def make_label(transactional_db):
    async def _make(project, name="Bug", color="#ff0000"):
        return await Label.objects.acreate(project=project, name=name, color=color)

    return _make


@pytest.mark.django_db(transaction=True)
class TestLabelsList:
    async def test_list_labels(
        self, client, user, token, make_team, make_membership, make_project, make_label
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_label(project)

        resp = await client.get(
            f"/api/projects/{project.id}/labels/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["name"] == "Bug"

    async def test_list_labels_empty(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/labels/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_list_labels_project_not_found(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{uuid.uuid4()}/labels/", **auth_headers(token)
        )
        assert resp.status_code == 403

    async def test_list_labels_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/labels/")
        assert resp.status_code == 403

    async def test_list_labels_pagination(
        self, client, user, token, make_team, make_membership, make_project, make_label
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        for i in range(4):
            await make_label(project, name=f"Label {i}", color=f"#ff{i:04d}")

        resp = await client.get(
            f"/api/projects/{project.id}/labels/?limit=2&offset=0",
            **auth_headers(token),
        )
        data = resp.json()
        assert data["total"] == 4
        assert len(data["items"]) == 2


@pytest.mark.django_db(transaction=True)
class TestLabelCreate:
    async def test_create_label(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/labels/",
            {"name": "Feature", "color": "#0000ff"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "Feature"

    async def test_create_label_missing_fields(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/labels/",
            {},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_label_duplicate_name(
        self, client, user, token, make_team, make_membership, make_project, make_label
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_label(project, name="Duplicate")

        resp = await client.post(
            f"/api/projects/{project.id}/labels/",
            {"name": "Duplicate", "color": "#123456"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_label_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.post(
            f"/api/projects/{project.id}/labels/",
            {"name": "Feature", "color": "#0000ff"},
            content_type="application/json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestLabelUpdate:
    async def test_update_label(
        self, client, user, token, make_team, make_membership, make_project, make_label
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        label = await make_label(project, name="Old Name")

        resp = await client.put(
            f"/api/labels/{label.id}/",
            {"name": "New Name", "color": "#00ff00"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "New Name"

    async def test_update_label_unauthenticated(
        self, client, user, make_team, make_project, make_label
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        label = await make_label(project)
        resp = await client.put(
            f"/api/labels/{label.id}/",
            {"name": "X", "color": "#000000"},
            content_type="application/json",
        )
        assert resp.status_code == 403

    async def test_delete_label(
        self, client, user, token, make_team, make_membership, make_project, make_label
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        label = await make_label(project)

        resp = await client.delete(f"/api/labels/{label.id}/", **auth_headers(token))
        assert resp.status_code == 200

    async def test_delete_label_unauthenticated(
        self, client, user, make_team, make_project, make_label
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        label = await make_label(project)
        resp = await client.delete(f"/api/labels/{label.id}/")
        assert resp.status_code == 403
