from asgiref.sync import async_to_sync
from rest_framework import serializers

from shared.repositories.user_repository import UserRepository
from shared.serializers.pagination import PaginatedSerializer

from .models import User, UserRole


def validate_digits_only(value, serializer_field=None):
    if not value:
        return value

    if not value.isdigit():
        raise serializers.ValidationError("Phone number must contain only digits.")

    if len(value) < 10:
        raise serializers.ValidationError(
            "Phone number must have at least 10 characters."
        )

    exclude_user_id = None
    if serializer_field is not None and hasattr(serializer_field, "parent"):
        instance = getattr(serializer_field.parent, "instance", None)
        if instance is not None:
            exclude_user_id = instance.pk

    if async_to_sync(UserRepository.exists_by_phone_number)(
        phone_number=value,
        exclude_user_id=exclude_user_id,
    ):
        raise serializers.ValidationError(
            "A user with this phone number already exists."
        )

    return value


validate_digits_only.requires_context = True


class UserCreateSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(
        validators=[validate_digits_only], required=True
    )

    class Meta:
        model = User
        fields = ["id", "email", "username", "first_name", "last_name", "phone_number"]
        extra_kwargs = {
            "id": {"read_only": False, "required": True},
            "email": {"required": True},
            "first_name": {"required": True},
            "last_name": {"required": True},
        }


class AdminCreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(min_length=8, write_only=True, required=True)
    phone_number = serializers.CharField(
        validators=[validate_digits_only], required=True
    )
    global_role = serializers.ChoiceField(
        choices=UserRole, default=UserRole.STANDARD, required=False
    )

    class Meta:
        model = User
        fields = [
            "email",
            "username",
            "first_name",
            "last_name",
            "password",
            "phone_number",
            "global_role",
        ]
        extra_kwargs = {
            "email": {"required": True},
            "first_name": {"required": True},
            "last_name": {"required": True},
        }


class UserUpdateSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(
        validators=[validate_digits_only], required=False
    )

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "phone_number",
            "discord_id",
            "slack_id",
        ]


class UserListSerializer(serializers.ModelSerializer):
    profile_picture = serializers.UUIDField(allow_null=True, required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "profile_picture",
        ]


class UserDetailSerializer(serializers.ModelSerializer):
    profile_picture = serializers.UUIDField(allow_null=True, required=False)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "profile_picture",
            "phone_number",
            "discord_id",
            "slack_id",
        ]


class UserMinimalSerializer(serializers.ModelSerializer):
    """Used inside team membership endpoints."""

    profile_picture = serializers.UUIDField(
        default=None,
        allow_null=True,
        required=False,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "profile_picture",
            "deleted_at",
        ]
        read_only_fields = fields


class PaginatedUserListSerializer(PaginatedSerializer):
    items = UserListSerializer(many=True)
