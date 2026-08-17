from projects.models import ProjectRole
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from teams.models import TeamRole
from users.models import UserRole


async def get_team_role(user, team_id: str) -> str | None:
    """Gets the user's role in a team."""
    if not user or not user.is_authenticated:
        return None

    if getattr(user, "global_role", None) == UserRole.SUPER_ADMIN:
        return TeamRole.OWNER

    return await TeamRepository.get_team_role(team_id=team_id, user_id=user.id)


async def get_project_role(user, project_id: str) -> str | None:
    """Gets the user's effective role for a project."""
    if not user or not user.is_authenticated:
        return None

    if getattr(user, "global_role", None) == UserRole.SUPER_ADMIN:
        return ProjectRole.OWNER

    team_membership = await TeamRepository.get_team_membership_by_project_id(
        project_id=project_id, user_id=user.id
    )

    if team_membership:
        if team_membership.role == TeamRole.OWNER:
            return ProjectRole.OWNER
        if team_membership.role == TeamRole.ADMIN:
            return ProjectRole.PROJECT_ADMIN

    project_membership = await ProjectRepository.get_project_membership(
        project_id=project_id, user_id=user.id
    )

    return project_membership.role if project_membership else None
