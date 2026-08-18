from asgiref.sync import async_to_sync
from rest_framework.permissions import BasePermission

from shared.permissions.permissions_map import TEAM_ROLE_PERMISSIONS, Perm
from shared.permissions.roles import get_team_role


class HasTeamPermission(BasePermission):
    required_permission: str | None = None

    def has_permission(self, request, view):
        team_id = view.kwargs.get("team_id")
        if not team_id:
            return False

        role = async_to_sync(get_team_role)(request.user, team_id)
        if not role:
            return False

        return self.required_permission in TEAM_ROLE_PERMISSIONS.get(role, set())


class CanViewTeam(HasTeamPermission):
    required_permission = Perm.TEAM_VIEW


class CanEditTeam(HasTeamPermission):
    required_permission = Perm.TEAM_EDIT


class CanDeleteTeam(HasTeamPermission):
    required_permission = Perm.TEAM_DELETE


class CanManageTeamMembers(HasTeamPermission):
    required_permission = Perm.TEAM_MANAGE_MEMBERS


class CanTransferTeamOwnership(HasTeamPermission):
    required_permission = Perm.TEAM_TRANSFER_OWNERSHIP


class CanCreateProject(HasTeamPermission):
    required_permission = Perm.PROJECT_CREATE
