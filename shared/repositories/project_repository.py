import uuid
from typing import List, Optional, Tuple

from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from attachments.models import EntityType
from comments.models import Comment
from projects.models import Project, ProjectMembership, ProjectRole
from shared.repositories.attachment_repository import (
    EntityAttachmentRepository,
    with_entity_attachments,
)
from shared.repositories.registry import register_repository
from shared.repositories.user_repository import get_user_with_avatar_prefetch
from sprints.models import Sprint
from tickets.models import Ticket
from users.models import User


@register_repository(EntityType.PROJECT)
class ProjectRepository:
    @staticmethod
    async def get_projects_by_user_id(
        user_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Project], int]:
        """Retrieves paginated active projects that a user belongs to."""
        queryset = (
            Project.objects.filter(
                memberships__user_id=user_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
                memberships__user__deleted_at__isnull=True,
                memberships__user__is_validated=True,
            )
            .select_related("created_by", "team")
            .distinct()
        )
        total = await queryset.acount()
        projects = [p async for p in queryset[offset : offset + limit]]
        return projects, total

    @staticmethod
    async def get_projects_by_team_id(
        team_id: str, simple: bool = True
    ) -> List[Project]:
        """Retrieves all active projects in a specific team."""
        queryset = Project.objects.filter(
            team_id=team_id,
            deleted_at__isnull=True,
            team__deleted_at__isnull=True,
        ).order_by("created_at")

        if not simple:
            queryset = queryset.select_related("created_by", "team")

        return [project async for project in queryset]

    @staticmethod
    async def get_projects_by_team_id_paginated(
        team_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Project], int]:
        """Retrieves paginated active projects in a specific team."""
        queryset = (
            Project.objects.filter(
                team_id=team_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .order_by("created_at")
        )
        total = await queryset.acount()
        projects = [p async for p in queryset[offset : offset + limit]]
        return projects, total

    @staticmethod
    async def get_by_id(
        project_id: str, with_attachments: bool = False
    ) -> Optional[Project]:
        queryset = Project.objects.filter(
            id=project_id,
            deleted_at__isnull=True,
            team__deleted_at__isnull=True,
        ).select_related("created_by", "team")

        if with_attachments:
            queryset = with_entity_attachments(queryset, EntityType.PROJECT)

        return await queryset.afirst()

    @staticmethod
    async def get_project_and_project_members(project_id: str) -> Optional[Project]:
        """
        Retrieves a project along with all active memberships + nested user objects
        """
        # Prefetch memberships and join their related user objects
        memberships_prefetch = Prefetch(
            "memberships",
            queryset=ProjectMembership.objects.filter(
                user__deleted_at__isnull=True, user__is_validated=True
            )
            .prefetch_related(get_user_with_avatar_prefetch("user"))
            .order_by("assigned_at"),
        )

        return await (
            Project.objects.filter(
                id=project_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .prefetch_related(memberships_prefetch)
            .afirst()
        )

    @staticmethod
    async def get_project_members_paginated(
        project_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[Optional[Project], List[ProjectMembership], int]:
        """
        Returns (project, paginated memberships, total).
        """
        project = await (
            Project.objects.filter(
                id=project_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .afirst()
        )

        if not project:
            return None, [], 0

        memberships_qs = (
            ProjectMembership.objects.filter(
                project_id=project_id,
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .prefetch_related(get_user_with_avatar_prefetch("user"))
            .order_by("assigned_at")
        )

        total = await memberships_qs.acount()
        memberships = [m async for m in memberships_qs[offset : offset + limit]]
        return project, memberships, total

    @staticmethod
    async def get_project_membership(
        project_id: str, user_id: str
    ) -> Optional[ProjectMembership]:
        """Retrieves a project membership for an active user and active project."""
        return await (
            ProjectMembership.objects.filter(
                project_id=project_id,
                user_id=user_id,
                project__deleted_at__isnull=True,
                project__team__deleted_at__isnull=True,
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .select_related("project", "user")
            .afirst()
        )

    @staticmethod
    async def get_member_ids(
        project_id: uuid.UUID | str,
        exclude_user_id: Optional[uuid.UUID | str] = None,
    ) -> List[uuid.UUID]:
        """Fetches user IDs of all members belonging to a project, optionally excluding a user."""
        qs = ProjectMembership.objects.filter(project_id=project_id)

        if exclude_user_id is not None:
            qs = qs.exclude(user_id=exclude_user_id)

        return [user_id async for user_id in qs.values_list("user_id", flat=True)]

    @staticmethod
    async def create_project(data: dict, team_id: str, creator_user: User) -> Project:
        """Creates a project and assigns creator_user as the owner atomically."""

        @sync_to_async
        def _create_project_sync():
            with transaction.atomic():
                project = Project.objects.create(
                    team_id=team_id,
                    name=data["name"],
                    key=data["key"].upper(),
                    description=data.get("description", ""),
                    created_by=creator_user,
                )

                ProjectMembership.objects.create(
                    project=project,
                    user=creator_user,
                    role=ProjectRole.OWNER,
                )
                return project

        return await _create_project_sync()

    @staticmethod
    def _soft_delete_projects_content(
        project_ids: List[uuid.UUID | str], now
    ) -> List[str]:
        """Soft-deletes sprints, tickets, and comments for given project IDs and returns deleted file IDs."""
        if not project_ids:
            return []

        # Gather ticket and comment IDs for this projects
        ticket_ids = list(
            Ticket.objects.filter(
                project_id__in=project_ids, deleted_at__isnull=True
            ).values_list("id", flat=True)
        )

        comment_ids = []
        if ticket_ids:
            comment_ids = list(
                Comment.objects.filter(
                    ticket_id__in=ticket_ids, deleted_at__isnull=True
                ).values_list("id", flat=True)
            )

        # Soft delete comments, tickets and sprints
        if comment_ids:
            Comment.objects.filter(id__in=comment_ids).update(
                deleted_at=now, updated_at=now
            )

        if ticket_ids:
            Ticket.objects.filter(id__in=ticket_ids).update(
                deleted_at=now, updated_at=now
            )

        Sprint.objects.filter(
            project_id__in=project_ids, deleted_at__isnull=True
        ).update(deleted_at=now)

        return EntityAttachmentRepository.get_file_ids_for_entity_map(
            {
                EntityType.PROJECT: project_ids,
                EntityType.TICKET: ticket_ids,
                EntityType.COMMENT: comment_ids,
            }
        )

    @staticmethod
    async def soft_delete_project(
        project_id: str | uuid.UUID,
    ) -> Tuple[bool, List[str]]:
        """
        Atomically soft-deletes a project and cascades to all its active tickets,
        comments and sprints.
        """
        now = timezone.now()

        @sync_to_async
        def _cascade_soft_delete_project() -> Tuple[bool, List[str]]:
            with transaction.atomic():
                project = Project.objects.filter(
                    id=project_id, deleted_at__isnull=True
                ).first()
                if not project:
                    return False, []

                project.deleted_at = now
                project.save(update_fields=["deleted_at"])

                file_ids = ProjectRepository._soft_delete_projects_content(
                    [project_id], now
                )
            return True, file_ids

        return await _cascade_soft_delete_project()

    @staticmethod
    async def add_project_membership(
        project: Project,
        user: User,
        role: str = ProjectRole.CONTRIBUTOR,
    ) -> ProjectMembership:
        """Adds a member to a project."""
        if project.deleted_at is not None:
            return None

        return await ProjectMembership.objects.acreate(
            project=project,
            user=user,
            role=role,
        )

    @staticmethod
    async def update_project_membership(
        project_id: str,
        user_id: str,
        role: str,
    ) -> bool:
        """Updates a user's role in a project."""
        membership = await ProjectMembership.objects.filter(
            project_id=project_id,
            user_id=user_id,
            project__deleted_at__isnull=True,
            project__team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        ).afirst()

        if not membership:
            return False

        membership.role = role
        await membership.asave(update_fields=["role"])
        return True

    @staticmethod
    async def delete_project_membership(project_id: str, user_id: str) -> bool:
        membership = await ProjectMembership.objects.filter(
            project_id=project_id,
            user_id=user_id,
            project__deleted_at__isnull=True,
            project__team__deleted_at__isnull=True,
        ).afirst()

        if not membership or membership.role == ProjectRole.OWNER:
            return False

        await membership.adelete()
        return True

    @staticmethod
    async def get_project_owner(project_id: str) -> Optional[ProjectMembership]:
        """Retrieves the active owner membership of a project."""
        return await (
            ProjectMembership.objects.filter(
                project_id=project_id,
                role=ProjectRole.OWNER,
                project__deleted_at__isnull=True,
                project__team__deleted_at__isnull=True,
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .select_related("user")
            .afirst()
        )

    @staticmethod
    async def transfer_ownership(
        project_id: str,
        current_owner_id: str,
        new_owner_id: str,
        demoted_role: str,
    ) -> None:
        """Atomically demotes the current project owner and promotes the new owner."""

        @sync_to_async
        def _transfer_sync():
            with transaction.atomic():
                ProjectMembership.objects.filter(
                    project_id=project_id,
                    user_id=current_owner_id,
                    role=ProjectRole.OWNER,
                    project__deleted_at__isnull=True,
                    project__team__deleted_at__isnull=True,
                ).update(role=demoted_role)

                ProjectMembership.objects.filter(
                    project_id=project_id,
                    user_id=new_owner_id,
                    project__deleted_at__isnull=True,
                    project__team__deleted_at__isnull=True,
                ).update(role=ProjectRole.OWNER)

        await _transfer_sync()

    @staticmethod
    async def get_user_owned_projects_count(
        user_id: str | uuid.UUID, team_id: Optional[str | uuid.UUID] = None
    ) -> int:
        """
        Counts active projects this user owns.
        If team_id is provided, filters by that team; otherwise counts across all active teams.
        """
        queryset = ProjectMembership.objects.filter(
            user_id=user_id,
            role=ProjectRole.OWNER,
            project__deleted_at__isnull=True,
            project__team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        )

        if team_id:
            queryset = queryset.filter(project__team_id=team_id)

        return await queryset.acount()

    @staticmethod
    async def cleanup_user_memberships(user_id: str) -> None:
        """Removes regular project memberships (ADMIN/MEMBER/CONTRIBUTOR/VIEWER) when user is soft-deleted."""
        await (
            ProjectMembership.objects.filter(
                user_id=user_id,
            )
            .exclude(role=ProjectRole.OWNER)
            .adelete()
        )
