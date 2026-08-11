import uuid
from typing import Optional

from django.db.models import QuerySet
from django.utils import timezone

from users.models import User


class UserRepository:
    @staticmethod
    def get_all_active() -> QuerySet[User]:
        """Fetch all non-soft-deleted users."""
        return User.objects.filter(deleted_at__isnull=True)

    @staticmethod
    def get_by_id(user_id: uuid.UUID | str) -> Optional[User]:
        """Retrieve an active user by ID."""
        try:
            return User.objects.get(pk=user_id, deleted_at__isnull=True)
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    def get_by_email(email: str) -> Optional[User]:
        """Retrieve an active user by email."""
        try:
            return User.objects.get(email=email, deleted_at__isnull=True)
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    def create(validated_data: dict) -> User:
        """Create and return a new user instance."""
        return User.objects.create(**validated_data)

    @staticmethod
    def soft_delete(user: User) -> User:
        """Soft-delete user by setting email to None and setting deleted_at."""
        user.email = None
        user.deleted_at = timezone.now()
        user.save()
        return user

    @staticmethod
    def exists_by_phone_number(phone_number: str) -> bool:
        """Check if an active user already exists with this phone number."""
        if not phone_number:
            return False
        return User.objects.filter(
            phone_number=phone_number, deleted_at__isnull=True
        ).exists()
