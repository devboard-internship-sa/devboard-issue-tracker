from typing import List, Optional

from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models import Prefetch

from projects.models import Project, ProjectMembership, ProjectRole
from users.models import User


class ProjectRepository:
    @staticmethod
    async def get_projects_by_user_id(user_id: str) -> List[Project]:
        """Retrieves all active projects that a user belongs to."""
        projects = []
        queryset = (
            Project.objects.filter(
                memberships__user_id=user_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
                memberships__user__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .distinct()
        )

        async for project in queryset:
            projects.append(project)

        return projects

    @staticmethod
    async def get_projects_by_team_id(team_id: str) -> List[Project]:
        """Retrieves all active projects in a specific team."""
        projects = []
        queryset = (
            Project.objects.filter(
                team_id=team_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .order_by("created_at")
        )

        async for project in queryset:
            projects.append(project)

        return projects

    @staticmethod
    async def get_project_by_id(project_id: str) -> Optional[Project]:
        return await (
            Project.objects.filter(
                id=project_id,
                deleted_at__isnull=True,
                team__deleted_at__isnull=True,
            )
            .select_related("created_by", "team")
            .afirst()
        )

    @staticmethod
    async def get_project_and_project_members(project_id: str) -> Optional[Project]:
        """
        Retrieves a project along with all active memberships + nested user objects
        """
        # Prefetch memberships and join their related user objects
        memberships_prefetch = Prefetch(
            "memberships",
            queryset=ProjectMembership.objects.filter(user__deleted_at__isnull=True)
            .select_related("user")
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
            )
            .select_related("project", "user")
            .afirst()
        )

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
    async def add_project_membership(
        project: Project,
        user: User,
        role: str = ProjectRole.CONTRIBUTOR,
    ) -> ProjectMembership:
        """Adds a member to a project."""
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
        ).afirst()

        if not membership or membership.role == ProjectRole.OWNER:
            return False

        await membership.adelete()
        return True
