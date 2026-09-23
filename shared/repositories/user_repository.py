import uuid
from typing import List, Optional, Tuple

from django.db.models import OuterRef, Prefetch, Subquery
from django.db.models.functions import Lower
from django.utils import timezone

from attachments.models import EntityAttachment, EntityType
from shared.repositories.registry import register_repository
from users.models import User


def with_profile_picture(queryset):
    """Annotates a User queryset with the file_id of their current avatar, if any."""
    avatar_subquery = EntityAttachment.objects.filter(
        entity_type=EntityType.USER,
        entity_id=OuterRef("pk"),
    ).values("file_id")[:1]

    return queryset.annotate(profile_picture=Subquery(avatar_subquery))


def get_user_with_avatar_prefetch(relation_name: str) -> Prefetch:
    """Creates a Prefetch object using the annotated User queryset."""
    user_qs = with_profile_picture(User.objects.all())
    return Prefetch(relation_name, queryset=user_qs)


@register_repository(EntityType.USER)
class UserRepository:
    @staticmethod
    async def get_all_active(
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[User], int]:
        """Fetch paginated verified, non-soft-deleted users annotated with their
        profile picture."""
        qs = with_profile_picture(
            User.objects.filter(is_validated=True, deleted_at__isnull=True)
        )
        total = await qs.acount()
        users = [user async for user in qs[offset : offset + limit]]
        return users, total

    @staticmethod
    async def get_by_id(user_id: uuid.UUID | str) -> Optional[User]:
        """Retrieve an active user by ID annotated with profile picture."""
        try:
            qs = with_profile_picture(
                User.objects.filter(
                    pk=user_id, deleted_at__isnull=True, is_validated=True
                )
            )
            return await qs.afirst()
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    async def get_by_email(email: str) -> Optional[User]:
        """Retrieve an active user by email."""
        try:
            return await User.objects.aget(email=email, deleted_at__isnull=True)
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    async def get_by_username(username: str) -> Optional[User]:
        """Retrieve an active user by username (case-insensitive)."""
        if not username:
            return None
        try:
            return await User.objects.aget(
                username__iexact=username,
                deleted_at__isnull=True,
                is_validated=True,
            )
        except (User.DoesNotExist, ValueError):
            return None

    @staticmethod
    async def get_user_ids_by_usernames_from_project(
        usernames: List[str], project_id: uuid.UUID
    ) -> List[uuid.UUID]:
        """
        Bulk fetches active, validated User IDs matching a list of usernames
        who are either members of the specified project.
        """
        if not usernames:
            return []

        queryset = (
            User.objects.annotate(username_lower=Lower("username"))
            .filter(
                username_lower__in=usernames,
                deleted_at__isnull=True,
                is_validated=True,
                project_memberships__project_id=project_id,
            )
            .values_list("id", flat=True)
            .distinct()
        )

        return [user_id async for user_id in queryset]

    @staticmethod
    async def exists_by_username(
        username: str, exclude_user_id: Optional[uuid.UUID | str] = None
    ) -> bool:
        """Check if an active user already exists with this username."""
        if not username:
            return False
        queryset = User.objects.filter(
            username__iexact=username, deleted_at__isnull=True
        )
        if exclude_user_id:
            queryset = queryset.exclude(pk=exclude_user_id)
        return await queryset.aexists()

    @staticmethod
    async def create(validated_data: dict) -> User:
        """Create and return a new user instance."""
        return await User.objects.acreate(**validated_data)

    @staticmethod
    async def soft_delete(user: User) -> User:
        """Soft-delete user by setting email/username to None and setting deleted_at."""
        user.email = None
        user.username = None
        user.deleted_at = timezone.now()
        await user.asave()
        return user

    @staticmethod
    async def exists_by_phone_number(
        phone_number: str,
        exclude_user_id: Optional[str | uuid.UUID] = None,
    ) -> bool:
        """Check if an active user already exists with this phone number, excluding
        an optional user ID."""
        if not phone_number:
            return False

        queryset = User.objects.filter(
            phone_number=phone_number,
            deleted_at__isnull=True,
        )

        if exclude_user_id is not None:
            queryset = queryset.exclude(pk=exclude_user_id)

        return await queryset.aexists()

    @staticmethod
    async def validate_user(user_id: uuid.UUID | str) -> bool:
        return await User.objects.filter(pk=user_id, deleted_at__isnull=True).aupdate(
            is_validated=True
        )
