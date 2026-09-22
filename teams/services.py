from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from devboard_issue_tracker.config import settings
from integrations.dispatchers import TeamEventDispatcher
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.repositories.user_repository import UserRepository
from shared.serializers.email import ResourceType
from shared.services.logging import logger
from shared.services.service_retry import call_service_with_retry
from teams.models import TeamRole
from users.models import User, UserRole


class TeamService:
    @staticmethod
    async def create_team_for_user(name: str, creator_user):
        """Creates a team and assigns creator_user as the owner."""
        return await TeamRepository.create_team(name=name, creator_user=creator_user)

    @staticmethod
    async def add_member_to_team(
        inviter: User, team_id: str, email: str, role: str = TeamRole.MEMBER
    ):
        """Validates user existence & membership rules before adding them to a team."""
        user = await UserRepository.get_by_email(email)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team = await TeamRepository.get_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        existing_membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=str(user.id)
        )
        if existing_membership:
            raise ValidationError({"user_id": "User is already a member of this team."})

        if role == TeamRole.OWNER:
            raise ValidationError("Cannot set role to 'owner' directly.")

        membership = await TeamRepository.add_team_membership(
            team=team, user=user, role=role
        )

        await TeamEventDispatcher.dispatch_team_member_added(
            team=team, inviter=inviter, invited=user, role=role
        )

        email_payload = {
            "resource_name": team.name,
            "member": {
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
            "email": user.email,
            "resource_type": ResourceType.TEAM,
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
    async def transfer_team_ownership(
        team_id: str,
        current_user: User,
        new_owner_id: str,
        role: str,
    ) -> None:
        """
        Transfers ownership of a team to another active member.
        Permitted for the current team owner or a Super Admin.
        Guarantees exactly one owner per team.
        """
        is_superadmin = (
            getattr(current_user, "global_role", None) == UserRole.SUPER_ADMIN
        )

        if role == TeamRole.OWNER:
            raise ValidationError(
                {"role": "Former owner must be demoted to 'admin' or 'member'."}
            )

        team = await TeamRepository.get_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        current_owner_membership = await TeamRepository.get_team_owner(team_id=team_id)

        if not current_owner_membership:
            raise ValidationError(
                {"message": "Team does not have an active owner to transfer from."}
            )

        actual_owner_id = str(current_owner_membership.user_id)

        if not is_superadmin and str(current_user.id) != actual_owner_id:
            raise PermissionDenied(
                "Only the current team owner or a Super Admin can transfer team ownership."
            )

        if actual_owner_id == str(new_owner_id):
            raise ValidationError(
                {"new_owner_id": "Target user is already the owner of this team."}
            )

        new_owner = await UserRepository.get_by_id(new_owner_id)
        if not new_owner:
            raise NotFound("Target user does not exist or is inactive.")

        target_membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=new_owner_id
        )
        if not target_membership:
            raise ValidationError(
                {"new_owner_id": "Target user is not a member of this team."}
            )

        await TeamRepository.transfer_ownership(
            team_id=team_id,
            current_owner_id=actual_owner_id,
            new_owner_id=new_owner_id,
            demoted_role=role,
        )

    @staticmethod
    async def remove_member_from_team(team_id: str, user_id: str) -> None:
        """Validates business rules and deletes a member from a team and its projects."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team = await TeamRepository.get_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=user_id
        )
        if not membership:
            raise NotFound("User is not a member of this team.")

        if membership.role == TeamRole.OWNER:
            raise ValidationError({"message": "Owner cannot be removed from the team."})

        owned_projects_count = await ProjectRepository.get_user_owned_projects_count(
            user_id=user_id, team_id=team_id
        )
        if owned_projects_count > 0:
            raise ValidationError(
                {
                    "message": (
                        "Cannot remove user from team. User is the owner of "
                        f"{owned_projects_count} project(s) in this team. "
                        "Please transfer project ownership first."
                    )
                }
            )

        deleted = await TeamRepository.delete_team_membership(
            team_id=team_id, user_id=user_id
        )
        if not deleted:
            raise ValidationError({"message": "Could not remove member from team."})

    @staticmethod
    async def update_team_member_role(
        team_id: str, user_id: str, role: str = TeamRole.MEMBER
    ) -> None:
        """Validates business rules and updates member role."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team = await TeamRepository.get_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=user_id
        )
        if not membership:
            raise NotFound("User is not a member of this team.")

        if membership.role == TeamRole.OWNER:
            raise ValidationError(
                {"message": "Cannot change the role of the team owner."}
            )

        if role == TeamRole.OWNER:
            raise ValidationError({"message": "Cannot set role to 'owner' directly."})

        updated = await TeamRepository.update_team_membership(
            team_id=team_id, user_id=user_id, role=role
        )

        if not updated:
            raise ValidationError({"message": "Could not update user role."})
