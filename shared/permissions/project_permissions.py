import uuid

from asgiref.sync import async_to_sync
from rest_framework.exceptions import NotFound
from rest_framework.permissions import BasePermission

from shared.permissions.permissions_map import (
    PROJECT_ROLE_PERMISSIONS,
    Perm,
)
from shared.permissions.roles import get_project_role
from shared.repositories.comment_repository import CommentRepository
from shared.repositories.label_repository import LabelRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.ticket_repository import TicketRepository
from users.models import UserRole


class HasProjectPermission(BasePermission):
    required_permission: str | None = None

    async def _resolve_project_id(self, view) -> str | uuid.UUID | None:
        """Extracts project_id from kwargs directly or resolves it via entity IDs."""
        kwargs = getattr(view, "kwargs", {})

        if "project_id" in kwargs:
            return kwargs["project_id"]

        if "ticket_id" in kwargs:
            ticket = await TicketRepository.get_by_id(kwargs["ticket_id"], simple=True)
            if not ticket:
                raise NotFound("Ticket not found.")
            return ticket.project_id

        if "sprint_id" in kwargs:
            sprint = await SprintRepository.get_by_id(kwargs["sprint_id"])
            if not sprint:
                raise NotFound("Sprint not found.")
            return sprint.project_id

        if "label_id" in kwargs:
            label = await LabelRepository.get_by_id(kwargs["label_id"])
            if not label:
                raise NotFound("Label not found.")
            return label.project_id

        if "comment_id" in kwargs:
            comment = await CommentRepository.get_by_id(kwargs["comment_id"])
            if not comment:
                raise NotFound("Comment not found.")
            ticket = await TicketRepository.get_by_id(comment.ticket_id, simple=True)
            if not ticket:
                raise NotFound("Ticket not found.")
            return ticket.project_id

        return None

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if getattr(request.user, "global_role", None) == UserRole.SUPER_ADMIN:
            return True

        project_id = async_to_sync(self._resolve_project_id)(view)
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


class CanManageProjectTickets(HasProjectPermission):
    required_permission = Perm.TICKET_MANAGE


class CanCreateComment(HasProjectPermission):
    required_permission = Perm.COMMENT_CREATE


class CanModerateComments(HasProjectPermission):
    required_permission = Perm.COMMENT_MODERATE
