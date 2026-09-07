import uuid
from enum import StrEnum
from typing import Any

from rest_framework.exceptions import NotFound, PermissionDenied

from attachments.models import EntityType
from shared.permissions.permissions_map import (
    PROJECT_ROLE_PERMISSIONS,
    TEAM_ROLE_PERMISSIONS,
    Perm,
)
from shared.permissions.roles import get_project_role, get_team_role
from shared.repositories.registry import REPO_REGISTRY
from shared.repositories.ticket_repository import TicketRepository
from users.models import UserRole


class AttachmentAction(StrEnum):
    READ = "read"
    UPLOAD = "upload"
    DELETE = "delete"

    @property
    def is_mutation(self) -> bool:
        return self in (AttachmentAction.UPLOAD, AttachmentAction.DELETE)


async def verify_entity_exists(entity_type: str, entity_id: uuid.UUID | str) -> Any:
    repo_cls = REPO_REGISTRY.get(str(entity_type).lower())
    if not repo_cls:
        raise NotFound(detail=f"Unsupported entity type: {entity_type}")

    entity = await repo_cls.get_by_id(entity_id)
    if not entity:
        raise NotFound(
            detail=f"{entity_type.capitalize()} with id {entity_id} not found."
        )
    return entity


async def _assert_project_perm(
    user, project_id: str | uuid.UUID, required_perm: str
) -> None:
    """Helper to verify user has a specific permission on a project."""
    role = await get_project_role(user, str(project_id))
    if not role or required_perm not in PROJECT_ROLE_PERMISSIONS.get(role, set()):
        raise PermissionDenied("You do not have permission to perform this action.")


async def assert_entity_access(
    user,
    entity_type: str,
    entity_id: uuid.UUID | str,
    action: AttachmentAction = AttachmentAction.READ,
) -> None:
    """
    Validates existence of the entity and ensures the requesting user
    has permission to perform the requested action.
    """
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication credentials were not provided.")

    entity = await verify_entity_exists(entity_type, entity_id)

    if getattr(user, "global_role", None) == UserRole.SUPER_ADMIN:
        return

    entity_str = str(entity_type).lower()

    # --- USER ---
    if entity_str == EntityType.USER:
        if action.is_mutation and str(user.id) != str(entity_id):
            raise PermissionDenied("You can only modify your own avatar.")
        return

    # --- TEAM ---
    if entity_str == EntityType.TEAM:
        team_role = await get_team_role(user, str(entity_id))
        perms = TEAM_ROLE_PERMISSIONS.get(team_role, set()) if team_role else set()

        required = Perm.TEAM_EDIT if action.is_mutation else Perm.TEAM_VIEW
        if required not in perms:
            raise PermissionDenied(
                "You do not have permission to perform this action on the team."
            )
        return

    # --- PROJECT ---
    if entity_str == EntityType.PROJECT:
        required = Perm.PROJECT_EDIT if action.is_mutation else Perm.PROJECT_VIEW
        await _assert_project_perm(user, entity_id, required)
        return

    # --- TICKET ---
    if entity_str == EntityType.TICKET:
        required = Perm.TICKET_MANAGE if action.is_mutation else Perm.PROJECT_VIEW
        await _assert_project_perm(user, entity.project_id, required)
        return

    # --- COMMENT ---
    if entity_str == EntityType.COMMENT:
        ticket = await TicketRepository.get_by_id(entity.ticket_id, simple=True)
        if not ticket:
            raise NotFound("Parent ticket for this comment was not found.")

        await _assert_project_perm(user, ticket.project_id, Perm.PROJECT_VIEW)

        if action.is_mutation:
            is_author = str(entity.author_id) == str(user.id)
            project_role = await get_project_role(user, str(ticket.project_id))
            can_moderate = Perm.COMMENT_MODERATE in PROJECT_ROLE_PERMISSIONS.get(
                project_role, set()
            )
            if not (is_author or can_moderate):
                raise PermissionDenied(
                    "You can only attach or delete files on your own comments."
                )
