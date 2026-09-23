import uuid

import pytest

from conftest import auth_headers


@pytest.mark.django_db(transaction=True)
class TestUsersList:
    async def test_list_users_superadmin(self, client, superadmin, superadmin_token):
        resp = await client.get("/api/users/", **auth_headers(superadmin_token))
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    async def test_list_users_forbidden_for_standard(self, client, user, token):
        resp = await client.get("/api/users/", **auth_headers(token))
        assert resp.status_code == 403

    async def test_list_users_unauthenticated(self, client):
        resp = await client.get("/api/users/")
        assert resp.status_code == 403

    async def test_list_users_pagination(self, client, superadmin, superadmin_token):
        resp = await client.get(
            "/api/users/?limit=1&offset=0", **auth_headers(superadmin_token)
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["limit"] == 1
        assert len(data["items"]) <= 1


@pytest.mark.django_db(transaction=True)
class TestUserDetail:
    async def test_get_own_profile(self, client, user, token):
        resp = await client.get(f"/api/users/{user.id}/", **auth_headers(token))
        assert resp.status_code == 200
        assert str(resp.json()["id"]) == str(user.id)

    async def test_get_other_user(self, client, user, token, make_user):
        other = await make_user()
        resp = await client.get(f"/api/users/{other.id}/", **auth_headers(token))
        assert resp.status_code == 200

    async def test_get_user_not_found(self, client, user, token):
        resp = await client.get(f"/api/users/{uuid.uuid4()}/", **auth_headers(token))
        assert resp.status_code == 404
