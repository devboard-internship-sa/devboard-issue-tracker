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

    @staticmethod
    async def remove_member_from_project(project_id: str, user_id: str) -> None:
        """Validates business rules and deletes a member from a project."""
        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            raise NotFound("Project not found")

        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        membership = await ProjectRepository.get_project_membership(
            project_id=project_id, user_id=user_id
        )
        if not membership:
            raise NotFound("User is not a member of this project.")

        if membership.role == ProjectRole.OWNER:
            raise ValidationError(
                {"message": "Owner cannot be removed from the project."}
            )

        deleted = await ProjectRepository.delete_project_membership(
            project_id=project_id, user_id=user_id
        )
        if not deleted:
            raise ValidationError({"message": "Could not remove member from project."})

    @staticmethod
    async def update_project_member_role(
        project_id: str, user_id: str, role: str
    ) -> None:
        """Validates business rules and updates a project member's role."""
        if role == ProjectRole.OWNER:
            raise ValidationError(
                {"role": "Cannot set role to 'owner' directly. Use ownership transfer."}
            )

        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            raise NotFound("Project does not exist.")

        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        membership = await ProjectRepository.get_project_membership(
            project_id=project_id, user_id=user_id
        )
        if not membership:
            raise NotFound("User is not a member of this project.")

        if membership.role == ProjectRole.OWNER:
            raise ValidationError(
                {"role": "Cannot change the role of the project owner."}
            )

        updated = await ProjectRepository.update_project_membership(
            project_id=project_id, user_id=user_id, role=role
        )

        if not updated:
            raise ValidationError({"message": "Could not update project member role."})
