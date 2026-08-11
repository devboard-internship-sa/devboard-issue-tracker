import uuid

from drf_spectacular.extensions import OpenApiAuthenticationExtension
from jose import JWTError, jwt
from rest_framework import authentication, exceptions

from devboard_issue_tracker.config import settings
from users.models import User


class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY.get_secret_value(),
                algorithms=[settings.ALGORITHM],
            )
        except JWTError:
            raise exceptions.AuthenticationFailed("Invalid or expired token")

        if payload.get("type") != "access":
            raise exceptions.AuthenticationFailed("Invalid token type")

        user_id_str = payload.get("sub")
        if not user_id_str:
            raise exceptions.AuthenticationFailed("Subject missing in token payload")

        try:
            user = User.objects.get(id=uuid.UUID(user_id_str), deleted_at__isnull=True)
        except (User.DoesNotExist, ValueError):
            raise exceptions.AuthenticationFailed("User inactive or not found")

        return (user, token)


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "authentication.authentication.JWTAuthentication"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
