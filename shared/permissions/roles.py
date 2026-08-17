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
