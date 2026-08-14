from shared.repositories.team_repository import TeamRepository


async def get_team_role(user, team_id: str) -> str | None:
    """Gets the user's role in a team."""
    if not user or not user.is_authenticated:
        return None

    if getattr(user, "global_role", None) == "super_admin":
        return "owner"

    return await TeamRepository.get_team_role(team_id=team_id, user_id=user.id)
