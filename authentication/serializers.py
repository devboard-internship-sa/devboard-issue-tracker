from rest_framework import serializers

from users.serializers import validate_digits_only

# --- Auth Request Serializers ---


class UserRegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(min_length=8, write_only=True, required=True)
    first_name = serializers.CharField(max_length=128, required=True)
    last_name = serializers.CharField(
        max_length=128,
        required=True,
    )
    phone_number = serializers.CharField(
        max_length=15,
        required=True,
        allow_blank=True,
        allow_null=True,
        validators=[validate_digits_only],
    )


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)


class UserCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    global_role = serializers.CharField(default="STANDARD")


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


class UserResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    global_role = serializers.CharField()


class TokenResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    token_type = serializers.CharField(default="bearer")
    user = UserResponseSerializer()


class RefreshTokenResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    token_type = serializers.CharField(default="bearer")


class MessageResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    user_id = serializers.CharField()


class PasswordResetResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
