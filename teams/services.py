from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from shared.repositories.team_repository import TeamRepository
from shared.repositories.user_repository import UserRepository
from teams.models import TeamRole


class TeamService:
    @staticmethod
    async def create_team_for_user(name: str, creator_user):
        """Creates a team and assigns creator_user as the owner."""
        return await TeamRepository.create_team(name=name, creator_user=creator_user)

    @staticmethod
    async def add_member_to_team(
        team_id: str, user_id: str, role: str = TeamRole.MEMBER
    ):
        """Validates user existence & membership rules before adding them to a team."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team = await TeamRepository.get_team_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        existing_membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=user_id
        )
        if existing_membership:
            raise ValidationError({"user_id": "User is already a member of this team."})

        if role == TeamRole.OWNER:
            raise ValidationError("Cannot set role to 'owner' directly.")

        return await TeamRepository.add_team_membership(team=team, user=user, role=role)

    @staticmethod
    async def transfer_team_ownership(
        team_id: str,
        current_user_id: str,
        new_owner_id: str,
        role: str,
    ):
        """Transfers ownership of a team from current_user to another member."""
        if role == TeamRole.OWNER:
            raise ValidationError(
                {"role": "Former owner must be demoted to 'admin' or 'member'."}
            )

        if str(current_user_id) == str(new_owner_id):
            raise ValidationError(
                {"new_owner_id": "User is already the owner of this team."}
            )

        team = await TeamRepository.get_team_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        current_membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=current_user_id
        )
        if not current_membership or current_membership.role != TeamRole.OWNER:
            raise PermissionDenied(
                "Only the current team owner can transfer team ownership."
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
            current_owner_id=current_user_id,
            new_owner_id=new_owner_id,
            demoted_role=role,
        )

    @staticmethod
    async def remove_member_from_team(team_id: str, user_id: str) -> None:
        """Validates business rules and deletes a member from a team."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User does not exist or is inactive.")

        team = await TeamRepository.get_team_by_id(team_id)
        if not team:
            raise NotFound("Team does not exist.")

        membership = await TeamRepository.get_team_membership(
            team_id=team_id, user_id=user_id
        )
        if not membership:
            raise NotFound("User is not a member of this team.")

        if membership.role == TeamRole.OWNER:
            raise ValidationError({"message": "Owner cannot be removed from the team."})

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

        team = await TeamRepository.get_team_by_id(team_id)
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
            raise ValidationError({"message": "Could update user role."})
