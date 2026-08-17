from rest_framework.exceptions import NotFound, ValidationError

from projects.models import ProjectRole
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.repositories.user_repository import UserRepository


class ProjectService:
    @staticmethod
    async def add_member_to_project(
        project_id: str, user_id: str, role: str = ProjectRole.CONTRIBUTOR
    ):
        """Validates user existence & membership rules before adding them to a project."""
        if role == ProjectRole.OWNER:
            raise ValidationError("Cannot set role to 'owner' directly.")

        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            raise NotFound("Project not found")

        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team_membership = await TeamRepository.get_team_membership(
            team_id=str(project.team_id), user_id=user_id
        )
        if not team_membership:
            raise ValidationError(
                {
                    "user_id": "User must be a member of the parent team to join this project."
                }
            )

        existing_membership = await ProjectRepository.get_project_membership(
            project_id=project_id, user_id=user_id
        )
        if existing_membership:
            raise ValidationError(
                {"user_id": "User is already a member of this project."}
            )

        return await ProjectRepository.add_project_membership(
            project=project, user=user, role=role
        )
