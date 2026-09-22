from rest_framework import serializers

from users.models import UserRole, username_validator
from users.serializers import validate_digits_only

# --- Auth Request Serializers ---


class AuthRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(min_length=8, write_only=True, required=True)
    username = serializers.CharField(
        validators=[username_validator], required=True, max_length=32
    )
    first_name = serializers.CharField(max_length=128, required=True)
    last_name = serializers.CharField(
        max_length=128,
        required=True,
    )
    phone_number = serializers.CharField(
        max_length=15,
        required=True,
        validators=[validate_digits_only],
    )


class AuthLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)


class AuthCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    global_role = serializers.ChoiceField(
        choices=UserRole.choices, default=UserRole.STANDARD
    )


class RefreshRequestSerializer(serializers.Serializer):
    refresh_token = serializers.CharField()


class EmailValidationRequestSerializer(serializers.Serializer):
    token = serializers.CharField()


class ChangePasswordRequestSerializer(serializers.Serializer):
    current_password = serializers.CharField(min_length=8, write_only=True)
    new_password = serializers.CharField(min_length=8, write_only=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmRequestSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=8, write_only=True)


# --- Auth Response Serializers ---


class AuthResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    global_role = serializers.CharField()


class TokenResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    token_type = serializers.CharField(default="bearer")
    user = AuthResponseSerializer()


class RefreshTokenResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    token_type = serializers.CharField(default="bearer")


class MessageResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    user_id = serializers.CharField()


class SimpleMessageResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
