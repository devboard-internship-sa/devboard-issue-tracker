from asgiref.sync import async_to_sync
from rest_framework.permissions import BasePermission

from shared.permissions.permissions_map import (
    PROJECT_ROLE_PERMISSIONS,
    Perm,
)
from shared.permissions.roles import get_project_role


class HasProjectPermission(BasePermission):
    required_permission: str | None = None

    def has_permission(self, request, view):
        project_id = view.kwargs.get("project_id")
        if not project_id:
            return False

        role = async_to_sync(get_project_role)(request.user, project_id)
        if not role:
            return False

        return self.required_permission in PROJECT_ROLE_PERMISSIONS.get(role, set())


class CanViewProject(HasProjectPermission):
    required_permission = Perm.PROJECT_VIEW


class CanEditProject(HasProjectPermission):
    required_permission = Perm.PROJECT_EDIT


class CanDeleteProject(HasProjectPermission):
    required_permission = Perm.PROJECT_DELETE


class CanManageProjectMembers(HasProjectPermission):
    required_permission = Perm.PROJECT_MANAGE_MEMBERS


class CanTransferProjectOwnership(HasProjectPermission):
    required_permission = Perm.PROJECT_TRANSFER_OWNERSHIP


class CanManageProjectLabels(HasProjectPermission):
    required_permission = Perm.LABEL_MANAGE


class CanManageSprint(HasProjectPermission):
    required_permission = Perm.SPRINT_MANAGE
