import uuid
from typing import Optional

from django.db.models import QuerySet
from django.utils import timezone

from users.models import User


class UserRepository:
    @staticmethod
    async def get_all_active() -> QuerySet[User]:
        """Fetch all verified, non-soft-deleted users."""
        return User.objects.filter(is_validated=True, deleted_at__isnull=True)

    @staticmethod
    async def get_by_id(user_id: uuid.UUID | str) -> Optional[User]:
        """Retrieve an active user by ID."""
        try:
            return await User.objects.aget(
                pk=user_id, deleted_at__isnull=True, is_validated=True
            )
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    async def get_by_email(email: str) -> Optional[User]:
        """Retrieve an active user by email."""
        try:
            return await User.objects.aget(
                email=email, deleted_at__isnull=True, is_validated=True
            )
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    async def create(validated_data: dict) -> User:
        """Create and return a new user instance."""
        return await User.objects.acreate(**validated_data)

    @staticmethod
    async def soft_delete(user: User) -> User:
        """Soft-delete user by setting email to None and setting deleted_at."""
        user.email = None
        user.deleted_at = timezone.now()
        await user.asave()
        return user

    @staticmethod
    async def exists_by_phone_number(phone_number: str) -> bool:
        """Check if an active user already exists with this phone number."""
        if not phone_number:
            return False
        return await User.objects.filter(
            phone_number=phone_number, deleted_at__isnull=True, is_validated=True
        ).aexists()

    @staticmethod
    async def validate_user(user_id: uuid.UUID | str) -> bool:
        return await User.objects.filter(pk=user_id, deleted_at__isnull=True).aupdate(
            is_validated=True
        )
