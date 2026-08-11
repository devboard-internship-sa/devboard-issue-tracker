from rest_framework import serializers

from .models import User


def validate_digits_only(value):
    if value and not value.isdigit():
        raise serializers.ValidationError("Phone number must contain only digits.")
    if len(value) < 10:
        raise serializers.ValidationError(
            "Phone number must have at least 10 characters."
        )
    return value


class UserCreateSerializer(serializers.ModelSerializer):
    phone_number = serializers.CharField(
        validators=[validate_digits_only], required=True
    )

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "phone_number"]
        extra_kwargs = {
            "id": {"read_only": False, "required": True},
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
        fields = ["first_name", "last_name", "phone_number"]


class UserListSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "first_name", "last_name", "email"]


class UserDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "profile_picture",
            "phone_number",
        ]
