from rest_framework.exceptions import NotFound, ValidationError

from devboard_issue_tracker.config import settings
from integrations.dispatchers import ProjectEventDispatcher
from projects.models import ProjectRole
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.repositories.user_repository import UserRepository
from shared.serializers.email import ResourceType
from shared.services.logging import logger
from shared.services.service_retry import call_service_with_retry
from users.models import User


class ProjectService:
    @staticmethod
    async def add_member_to_project(
        inviter: User,
        project_id: str,
        email: str,
        role: str = ProjectRole.CONTRIBUTOR,
    ):
        """Validates user existence & membership rules before adding them to a project."""
        if role == ProjectRole.OWNER:
            raise ValidationError("Cannot set role to 'owner' directly.")

        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            raise NotFound("Project not found")

        user = await UserRepository.get_by_email(email)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team_membership = await TeamRepository.get_team_membership(
            team_id=str(project.team_id), user_id=str(user.id)
        )
        if not team_membership:
            raise ValidationError(
                {
                    "email": "User must be a member of the parent team to join this project."
                }
            )

        existing_membership = await ProjectRepository.get_project_membership(
            project_id=project_id, user_id=str(user.id)
        )
        if existing_membership:
            raise ValidationError(
                {"user_id": "User is already a member of this project."}
            )

        membership = await ProjectRepository.add_project_membership(
            project=project, user=user, role=role
        )

        await ProjectEventDispatcher.dispatch_project_member_added(
            project=project, inviter=inviter, invited=user, role=role
        )

        email_payload = {
            "resource_name": project.name,
            "member": {
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
            "email": user.email,
            "resource_type": ResourceType.PROJECT,
        }

        try:
            await call_service_with_retry(
                base_url=settings.DEVBOARD_EMAIL_URL,
                endpoint="/api/email/member-assign",
                method="POST",
                data=email_payload,
                max_retries=3,
                base_delay=1.0,
            )
        except Exception as e:
            logger.warning(f"Failed to deliver member assign email: {e}")

        return membership

    @staticmethod
    async def remove_member_from_project(project_id: str, user_id: str) -> None:
        """Validates business rules and deletes a member from a project."""
        project = await ProjectRepository.get_by_id(project_id)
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

        project = await ProjectRepository.get_by_id(project_id)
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

    @staticmethod
    async def transfer_project_ownership(
        project_id: str,
        new_owner_id: str,
        role: str,
    ) -> None:
        """
        Transfers ownership of a project to another active project member.
        Guarantees exactly one owner per project.
        """
        if role == ProjectRole.OWNER:
            raise ValidationError(
                {
                    "role": "Former owner must be demoted to 'project_admin', 'contributor', or 'viewer'."
                }
            )

        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            raise NotFound("Project does not exist.")

        current_owner_membership = await ProjectRepository.get_project_owner(
            project_id=project_id
        )
        if not current_owner_membership:
            raise ValidationError(
                {"message": "Project does not have an active owner to transfer from."}
            )

        actual_owner_id = str(current_owner_membership.user_id)

        if actual_owner_id == str(new_owner_id):
            raise ValidationError(
                {"new_owner_id": "Target user is already the owner of this project."}
            )

        new_owner = await UserRepository.get_by_id(str(new_owner_id))
        if not new_owner:
            raise NotFound("Target user does not exist or is inactive.")

        target_membership = await ProjectRepository.get_project_membership(
            project_id=project_id, user_id=str(new_owner_id)
        )
        if not target_membership:
            raise ValidationError(
                {"new_owner_id": "Target user is not a member of this project."}
            )

        await ProjectRepository.transfer_ownership(
            project_id=project_id,
            current_owner_id=actual_owner_id,
            new_owner_id=str(new_owner_id),
            demoted_role=role,
        )
