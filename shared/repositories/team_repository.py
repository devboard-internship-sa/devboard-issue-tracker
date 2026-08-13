from typing import List, Optional

from django.db import transaction
from django.utils import timezone

from teams.models import Team, TeamMembership, TeamRole
from users.models import User


class TeamRepository:
    @staticmethod
    async def get_teams_by_user_id(user_id: str) -> List[Team]:
        """Retrieves all active teams that a user belongs to."""
        teams = []
        queryset = (
            Team.objects.filter(
                memberships__user_id=user_id,
                deleted_at__isnull=True,
            )
            .select_related("created_by")
            .distinct()
        )

        async for team in queryset:
            teams.append(team)

        return teams

    @staticmethod
    async def get_team_by_id(team_id: str) -> Optional[Team]:
        return await (
            Team.objects.filter(id=team_id, deleted_at__isnull=True)
            .select_related("created_by")
            .afirst()
        )

    @staticmethod
    async def create_team(name: str, creator_user: User) -> Team:
        """Creates a team and assigns creator_user as the owner."""
        async with transaction.atomic():
            team = await Team.objects.acreate(name=name, created_by=creator_user)

            await TeamMembership.objects.acreate(
                team=team,
                user=creator_user,
                role=TeamRole.OWNER,
            )

            return team

    @staticmethod
    async def soft_delete_team(team_id: str) -> bool:
        team = await TeamRepository.get_team_by_id(team_id)
        if not team:
            return False

        team.deleted_at = timezone.now()
        await team.asave(update_fields=["deleted_at"])
        return True

    @staticmethod
    async def add_team_membership(
        team: Team,
        user: User,
        role: str = TeamRole.MEMBER,
    ) -> TeamMembership:
        """Adds a user to a team with a specific role."""
        return await TeamMembership.objects.acreate(
            team=team,
            user=user,
            role=role,
        )

    @staticmethod
    async def get_team_membership(
        team_id: str, user_id: str
    ) -> Optional[TeamMembership]:
        """Retrieves a specific TeamMembership."""
        return await (
            TeamMembership.objects.filter(team_id=team_id, user_id=user_id)
            .select_related("user", "team")
            .afirst()
        )

    @staticmethod
    async def delete_team_membership(team_id: str, user_id: str) -> bool:
        membership = await TeamMembership.objects.filter(
            team_id=team_id, user_id=user_id
        ).afirst()

        if not membership:
            return False

        await membership.adelete()
        return True
