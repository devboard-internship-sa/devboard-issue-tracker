from typing import List, Optional, Tuple

from asgiref.sync import sync_to_async
from django.db import models, transaction
from django.db.models import Count, Prefetch
from django.utils import timezone

from attachments.models import EntityType
from comments.models import Comment
from projects.models import Project, ProjectMembership
from shared.repositories.attachment_repository import (
    EntityAttachmentRepository,
    with_entity_attachments,
)
from shared.repositories.registry import register_repository
from shared.repositories.user_repository import get_user_with_avatar_prefetch
from sprints.models import Sprint
from teams.models import Team, TeamMembership, TeamRole
from tickets.models import Ticket
from users.models import User


@register_repository(EntityType.TEAM)
class TeamRepository:
    @staticmethod
    async def get_teams_by_user_id(user_id: str) -> List[Team]:
        """Retrieves all active teams that a user belongs to."""
        teams = []
        queryset = (
            Team.objects.filter(
                memberships__user_id=user_id,
                deleted_at__isnull=True,
                memberships__user__deleted_at__isnull=True,
                memberships__user__is_validated=True,
            )
            .select_related("created_by")
            .distinct()
        )

        async for team in queryset:
            teams.append(team)

        return teams

    @staticmethod
    async def get_by_id(team_id: str, with_attachments: bool = False) -> Optional[Team]:
        """
        Retrieves a single team by ID.
        Optionally attaches file_ids when with_attachments=True.
        """
        queryset = Team.objects.filter(
            id=team_id, deleted_at__isnull=True
        ).select_related("created_by")

        if with_attachments:
            queryset = with_entity_attachments(queryset, EntityType.TEAM)

        queryset = queryset.annotate(
            member_count=Count(
                "memberships",
                filter=models.Q(
                    memberships__user__deleted_at__isnull=True,
                    memberships__user__is_validated=True,
                ),
                distinct=True,
            )
        )
        return await queryset.afirst()

    @staticmethod
    async def get_team_and_team_members(team_id: str) -> Optional[Team]:
        """
        Retrieves a team along with all active memberships + nested user objects
        """
        # Prefetch memberships and join their related user objects
        memberships_prefetch = Prefetch(
            "memberships",
            queryset=TeamMembership.objects.filter(
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .prefetch_related(get_user_with_avatar_prefetch("user"))
            .order_by("joined_at"),
        )

        return await (
            Team.objects.filter(id=team_id, deleted_at__isnull=True)
            .select_related("created_by")
            .prefetch_related(memberships_prefetch)
            .afirst()
        )

    @staticmethod
    async def get_team_role(team_id: str, user_id: str) -> str | None:
        membership = await TeamMembership.objects.filter(
            team_id=team_id,
            user_id=user_id,
            team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        ).afirst()

        return membership.role if membership else None

    @staticmethod
    async def create_team(name: str, creator_user: User) -> Team:
        """Creates a team and assigns creator_user as the owner atomically."""

        @sync_to_async
        def _create_team_sync():
            with transaction.atomic():
                team = Team.objects.create(name=name, created_by=creator_user)
                TeamMembership.objects.create(
                    team=team,
                    user=creator_user,
                    role=TeamRole.OWNER,
                )
                return team

        return await _create_team_sync()

    @staticmethod
    async def soft_delete_team(team_id: str) -> Tuple[bool, List[str]]:
        """Atomically soft-deletes a team and cascades to all its active
        projects, sprints, tickets and comments. Hard-deletes local EntityAttachment
        rows for the team, project, tickets and comments"""

        now = timezone.now()

        @sync_to_async
        def _cascade_soft_delete_team() -> Tuple[bool, List[str]]:
            with transaction.atomic():
                team = Team.objects.filter(id=team_id, deleted_at__isnull=True).first()
                if not team:
                    return False, []

                team.deleted_at = now
                team.save(update_fields=["deleted_at"])

                # Gather all active projects, tickets and comments IDS belonging to this team
                project_ids = list(
                    Project.objects.filter(
                        team_id=team_id, deleted_at__isnull=True
                    ).values_list("id", flat=True)
                )

                ticket_ids = []
                if project_ids:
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

                # Soft delete projects, spints, tickets, comments
                if project_ids:
                    Project.objects.filter(id__in=project_ids).update(deleted_at=now)
                    Sprint.objects.filter(
                        project_id__in=project_ids,
                        deleted_at__isnull=True,
                    ).update(deleted_at=now)

                if comment_ids:
                    Comment.objects.filter(id__in=comment_ids).update(
                        deleted_at=now, updated_at=now
                    )

                if ticket_ids:
                    Ticket.objects.filter(id__in=ticket_ids).update(
                        deleted_at=now, updated_at=now
                    )

                # Hard delete local attachments for team, project, sprint, tickets and comments

                team_file_ids = (
                    EntityAttachmentRepository.delete_attachments_for_entities(
                        EntityType.TEAM, [team_id]
                    )
                )
                project_file_ids = (
                    EntityAttachmentRepository.delete_attachments_for_entities(
                        EntityType.PROJECT, project_ids
                    )
                )
                ticket_file_ids = (
                    EntityAttachmentRepository.delete_attachments_for_entities(
                        EntityType.TICKET, ticket_ids
                    )
                )
                comment_file_ids = (
                    EntityAttachmentRepository.delete_attachments_for_entities(
                        EntityType.COMMENT, comment_ids
                    )
                )

                all_file_ids = (
                    team_file_ids
                    + project_file_ids
                    + ticket_file_ids
                    + comment_file_ids
                )
                return True, all_file_ids

        return await _cascade_soft_delete_team()

    @staticmethod
    async def add_team_membership(
        team: Team,
        user: User,
        role: str = TeamRole.MEMBER,
    ) -> Optional[TeamMembership]:
        """Adds a user to a team with a specific role."""
        if team.deleted_at is not None:
            return None

        return await TeamMembership.objects.acreate(
            team=team,
            user=user,
            role=role,
        )

    @staticmethod
    async def update_team_membership(
        team_id: str,
        user_id: str,
        role: str = TeamRole.MEMBER,
    ) -> bool:
        """Update user role."""
        membership = await TeamMembership.objects.filter(
            team_id=team_id,
            user_id=user_id,
            team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        ).afirst()

        if not membership:
            return False

        membership.role = role
        await membership.asave(update_fields=["role"])
        return True

    @staticmethod
    async def get_team_membership(
        team_id: str, user_id: str
    ) -> Optional[TeamMembership]:
        """Retrieves a specific TeamMembership."""
        return await (
            TeamMembership.objects.filter(
                team_id=team_id,
                user_id=user_id,
                team__deleted_at__isnull=True,
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .select_related("user", "team")
            .afirst()
        )

    @staticmethod
    async def get_team_owner(team_id: str) -> Optional[TeamMembership]:
        """Retrieves the team owner."""
        return await TeamMembership.objects.filter(
            team_id=team_id,
            role=TeamRole.OWNER,
            team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        ).afirst()

    @staticmethod
    async def delete_team_membership(team_id: str, user_id: str) -> bool:
        """Atomically deletes a user's team membership and all child project memberships."""

        @sync_to_async
        def _delete_sync():
            with transaction.atomic():
                deleted_count, _ = (
                    TeamMembership.objects.filter(
                        team_id=team_id,
                        user_id=user_id,
                        team__deleted_at__isnull=True,
                    )
                    .exclude(role=TeamRole.OWNER)
                    .delete()
                )

                if deleted_count == 0:
                    return False

                ProjectMembership.objects.filter(
                    project__team_id=team_id,
                    project__deleted_at__isnull=True,
                    user_id=user_id,
                ).delete()

                return True

        return await _delete_sync()

    @staticmethod
    async def transfer_ownership(
        team_id: str,
        current_owner_id: str,
        new_owner_id: str,
        demoted_role: str,
    ) -> None:
        """Atomically demotes the current owner and promotes the new owner."""

        @sync_to_async
        def _transfer_sync():
            with transaction.atomic():
                TeamMembership.objects.filter(
                    team_id=team_id,
                    user_id=current_owner_id,
                    role=TeamRole.OWNER,
                    team__deleted_at__isnull=True,
                ).update(role=demoted_role)

                TeamMembership.objects.filter(
                    team_id=team_id,
                    user_id=new_owner_id,
                    team__deleted_at__isnull=True,
                ).update(role=TeamRole.OWNER)

        await _transfer_sync()

    @staticmethod
    async def get_owned_teams_count(user_id: str) -> int:
        """Returns how many active teams this user is currently the OWNER of."""
        return await TeamMembership.objects.filter(
            user_id=user_id,
            role=TeamRole.OWNER,
            team__deleted_at__isnull=True,
            user__deleted_at__isnull=True,
            user__is_validated=True,
        ).acount()

    @staticmethod
    async def cleanup_user_memberships(user_id: str) -> None:
        """Removes regular memberships (ADMIN/MEMBER) when user is soft-deleted."""
        await TeamMembership.objects.filter(
            user_id=user_id,
            role__in=[TeamRole.ADMIN, TeamRole.MEMBER],
        ).adelete()

    @staticmethod
    async def get_team_membership_by_project_id(
        project_id: str, user_id: str
    ) -> Optional[TeamMembership]:
        """Gets team membership for the team that owns the project."""
        return await (
            TeamMembership.objects.filter(
                team__projects__id=project_id,
                team__projects__deleted_at__isnull=True,
                team__deleted_at__isnull=True,
                user_id=user_id,
                user__deleted_at__isnull=True,
                user__is_validated=True,
            )
            .select_related("team")
            .afirst()
        )
