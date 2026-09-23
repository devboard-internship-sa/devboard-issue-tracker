import uuid

import pytest

from comments.models import Comment
from conftest import auth_headers, make_token
from teams.models import TeamRole
from tickets.models import Ticket, TicketType


@pytest.fixture
def make_ticket_simple(transactional_db):
    async def _make(project, created_by):
        await project.__class__.objects.filter(pk=project.pk).aupdate(
            ticket_counter=project.ticket_counter + 1
        )
        await project.arefresh_from_db()
        return await Ticket.objects.acreate(
            project=project,
            number=project.ticket_counter,
            title="Ticket",
            type=TicketType.TASK,
            created_by=created_by,
        )

    return _make


@pytest.fixture
def make_comment(transactional_db):
    async def _make(ticket, author, body="A comment"):
        return await Comment.objects.acreate(ticket=ticket, author=author, content=body)

    return _make


@pytest.mark.django_db(transaction=True)
class TestCommentsList:
    async def test_list_comments(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        await make_comment(ticket, user)

        resp = await client.get(
            f"/api/tickets/{ticket.id}/comments/", **auth_headers(token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["content"] == "A comment"

    async def test_list_comments_empty(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)

        resp = await client.get(
            f"/api/tickets/{ticket.id}/comments/", **auth_headers(token)
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_list_comments_ticket_not_found(self, client, user, token):
        resp = await client.get(
            f"/api/tickets/{uuid.uuid4()}/comments/", **auth_headers(token)
        )
        assert resp.status_code == 404

    async def test_list_comments_pagination(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        for i in range(5):
            await make_comment(ticket, user, body=f"Comment {i}")

        resp = await client.get(
            f"/api/tickets/{ticket.id}/comments/?limit=2&offset=0",
            **auth_headers(token),
        )
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5

    async def test_list_comments_unauthenticated(
        self, client, user, make_team, make_project, make_ticket_simple
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        resp = await client.get(f"/api/tickets/{ticket.id}/comments/")
        assert resp.status_code == 403

    async def test_list_comments_ticket_not_found_authenticated(
        self, client, user, token
    ):
        resp = await client.get(
            f"/api/tickets/{uuid.uuid4()}/comments/", **auth_headers(token)
        )
        assert resp.status_code == 404


@pytest.mark.django_db(transaction=True)
class TestCommentCreate:
    async def test_create_comment(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)

        resp = await client.post(
            f"/api/tickets/{ticket.id}/comments/",
            {"content": "A new comment"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["content"] == "A new comment"

    async def test_create_comment_empty_content(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)

        resp = await client.post(
            f"/api/tickets/{ticket.id}/comments/",
            {"content": ""},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 400

    async def test_create_comment_unauthenticated(
        self, client, user, make_team, make_project, make_ticket_simple
    ):
        team = await make_team(user)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        resp = await client.post(
            f"/api/tickets/{ticket.id}/comments/",
            {"content": "hello"},
            content_type="application/json",
        )
        assert resp.status_code == 403

    async def test_create_comment_ticket_not_found(self, client, user, token):
        resp = await client.post(
            f"/api/tickets/{uuid.uuid4()}/comments/",
            {"content": "hello"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 404


@pytest.mark.django_db(transaction=True)
class TestCommentUpdate:
    async def test_update_comment(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        comment = await make_comment(ticket, user)

        resp = await client.put(
            f"/api/comments/{comment.id}/",
            {"content": "Edited content"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["content"] == "Edited content"

    async def test_update_comment_other_user(
        self,
        client,
        user,
        make_user,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        comment = await make_comment(ticket, user)

        other = await make_user()
        other_token = make_token(other)

        resp = await client.put(
            f"/api/comments/{comment.id}/",
            {"content": "Unauthorized edit"},
            content_type="application/json",
            **auth_headers(other_token),
        )
        assert resp.status_code == 403

    async def test_update_comment_not_found(self, client, user, token):
        resp = await client.put(
            f"/api/comments/{uuid.uuid4()}/",
            {"content": "x"},
            content_type="application/json",
            **auth_headers(token),
        )
        assert resp.status_code == 404


@pytest.mark.django_db(transaction=True)
class TestCommentDelete:
    async def test_delete_comment(
        self,
        client,
        user,
        token,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        comment = await make_comment(ticket, user)

        resp = await client.delete(
            f"/api/comments/{comment.id}/", **auth_headers(token)
        )
        assert resp.status_code == 204

    async def test_delete_comment_other_user(
        self,
        client,
        user,
        make_user,
        make_team,
        make_membership,
        make_project,
        make_ticket_simple,
        make_comment,
    ):
        team = await make_team(user)
        await make_membership(team, user, TeamRole.OWNER)
        project = await make_project(team, user)
        ticket = await make_ticket_simple(project, user)
        comment = await make_comment(ticket, user)

        other = await make_user()
        other_token = make_token(other)

        resp = await client.delete(
            f"/api/comments/{comment.id}/", **auth_headers(other_token)
        )
        assert resp.status_code == 403

    async def test_delete_comment_not_found(self, client, user, token):
        resp = await client.delete(
            f"/api/comments/{uuid.uuid4()}/", **auth_headers(token)
        )
        assert resp.status_code == 404
