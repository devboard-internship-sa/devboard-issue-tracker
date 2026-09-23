import uuid

import pytest

from conftest import auth_headers
from teams.models import TeamRole
from tickets.models import Ticket, TicketStatus, TicketType


@pytest.fixture
def make_ticket(transactional_db):
    async def _make(
        project,
        created_by,
        title="Test Ticket",
        ticket_type=TicketType.TASK,
        status=TicketStatus.TO_DO,
    ):
        await project.__class__.objects.filter(pk=project.pk).aupdate(
            ticket_counter=project.ticket_counter + 1
        )
        await project.arefresh_from_db()
        return await Ticket.objects.acreate(
            project=project,
            number=project.ticket_counter,
            title=title,
            type=ticket_type,
            status=status,
            created_by=created_by,
        )

    return _make


@pytest.mark.django_db(transaction=True)
class TestTicketList:
    async def test_list_tickets(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_ticket(project, user)

        resp = await client.get(
            f"/api/projects/{project.id}/tickets/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Test Ticket"

    async def test_list_tickets_empty(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/tickets/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_list_tickets_pagination(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        for i in range(5):
            await make_ticket(project, user, title=f"Ticket {i}")

        resp = await client.get(
            f"/api/projects/{project.id}/tickets/?limit=2&offset=0",
            **auth_headers(token),
        )
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5

    async def test_list_tickets_project_not_found(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{uuid.uuid4()}/tickets/", **auth_headers(token)
        )
        assert resp.status_code == 403

    async def test_list_tickets_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/tickets/")
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestTicketCreate:
    async def test_create_ticket(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/tickets/",
            {"title": "New Ticket", "type": "task"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["title"] == "New Ticket"

    async def test_create_ticket_missing_title(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/tickets/",
            {"type": "task"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_ticket_invalid_type(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.post(
            f"/api/projects/{project.id}/tickets/",
            {"title": "Bad", "type": "invalid_type"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400


@pytest.mark.django_db(transaction=True)
class TestTicketDetail:
    async def test_get_ticket(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket(project, user)

        resp = await client.get(f"/api/tickets/{ticket.id}/", **auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["title"] == "Test Ticket"

    async def test_get_ticket_not_found(self, client, user, token):
        resp = await client.get(f"/api/tickets/{uuid.uuid4()}/", **auth_headers(token))
        assert resp.status_code == 404

    async def test_get_ticket_unauthenticated(
        self, client, user, make_team, make_project, make_ticket
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        ticket = await make_ticket(project, user)
        resp = await client.get(f"/api/tickets/{ticket.id}/")
        assert resp.status_code == 403

    async def test_update_ticket(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket(project, user)

        resp = await client.put(
            f"/api/tickets/{ticket.id}/",
            {"title": "Updated Title", "type": "task"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title"

    async def test_delete_ticket(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket(project, user)

        resp = await client.delete(f"/api/tickets/{ticket.id}/", **auth_headers(token))
        assert resp.status_code == 204


@pytest.mark.django_db(transaction=True)
class TestProjectBoard:
    async def test_list_backlog(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_ticket(project, user)

        resp = await client.get(
            f"/api/projects/{project.id}/backlog/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] >= 1

    async def test_list_board(
        self, client, user, token, make_team, make_membership, make_project
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)

        resp = await client.get(
            f"/api/projects/{project.id}/board/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert data["total"] == 0

    async def test_list_backlog_unauthenticated(
        self, client, user, make_team, make_project
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        resp = await client.get(f"/api/projects/{project.id}/backlog/")
        assert resp.status_code == 403

    async def test_list_tickets_filter_by_type(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_ticket(project, user, ticket_type=TicketType.TASK)
        await make_ticket(project, user, ticket_type=TicketType.BUG, title="Bug ticket")

        resp = await client.get(
            f"/api/projects/{project.id}/tickets/?type=bug", **auth_headers(token)
        )
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["type"] == "bug"

    async def test_list_tickets_filter_by_status(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        await make_ticket(project, user, status=TicketStatus.TO_DO)
        await make_ticket(
            project, user, title="In Progress", status=TicketStatus.IN_PROGRESS
        )

        resp = await client.get(
            f"/api/projects/{project.id}/tickets/?status=in_progress",
            **auth_headers(token),
        )
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["status"] == "in_progress"


@pytest.mark.django_db(transaction=True)
class TestTicketChildren:
    async def test_list_children(
        self, client, user, token, make_team, make_membership, make_project, make_ticket
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        parent = await make_ticket(project, user, ticket_type=TicketType.TASK)

        await project.__class__.objects.filter(pk=project.pk).aupdate(
            ticket_counter=project.ticket_counter + 1
        )
        await project.arefresh_from_db()
        await Ticket.objects.acreate(
            project=project,
            number=project.ticket_counter,
            title="Child",
            type=TicketType.SUBTASK,
            created_by=user,
            parent=parent,
        )

        resp = await client.get(
            f"/api/tickets/{parent.id}/children/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["title"] == "Child"
