import uuid
from datetime import datetime, timedelta, timezone

import pytest
from django.test import AsyncClient
from jose import jwt

from devboard_issue_tracker.config import settings
from projects.models import Project, ProjectMembership, ProjectRole
from teams.models import Team, TeamMembership, TeamRole
from users.models import User


def make_token(user, role="standard"):
    payload = {
        "sub": str(user.id),
        "type": "access",
        "global_role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.ALGORITHM,
    )


def auth_headers(token):
    return {"headers": {"Authorization": f"Bearer {token}"}}


@pytest.fixture
def make_user(transactional_db):
    async def _make(email=None, role="standard", validated=True):
        uid = uuid.uuid4()
        return await User.objects.acreate(
            id=uid,
            email=email or f"user_{uid.hex[:8]}@test.com",
            first_name="Test",
            last_name="User",
            phone_number="0000000000",
            username=f"user_{uid.hex[:8]}",
            is_validated=validated,
        )

    return _make


@pytest.fixture
async def user(make_user):
    return await make_user()


@pytest.fixture
async def superadmin(make_user):
    return await make_user(role="super_admin")


@pytest.fixture
def token(user):
    return make_token(user)


@pytest.fixture
def superadmin_token(superadmin):
    return make_token(superadmin, role="super_admin")


@pytest.fixture
def client():
    return AsyncClient()


@pytest.fixture
def make_team(transactional_db):
    async def _make(created_by, name="Test Team"):
        return await Team.objects.acreate(name=name, created_by=created_by)

    return _make


@pytest.fixture
def make_membership(transactional_db):
    async def _make(team, user, role=TeamRole.MEMBER):
        return await TeamMembership.objects.acreate(team=team, user=user, role=role)

    return _make


@pytest.fixture
def make_project(transactional_db):
    async def _make(team, created_by, name="Test Project", key="TST"):
        project = await Project.objects.acreate(
            team=team, name=name, key=key, created_by=created_by
        )
        await ProjectMembership.objects.acreate(
            project=project, user=created_by, role=ProjectRole.OWNER
        )
        return project

    return _make
