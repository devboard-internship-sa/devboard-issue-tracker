from asgiref.sync import async_to_sync
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from jose import JWTError, jwt
from rest_framework import authentication, exceptions

from devboard_issue_tracker.config import settings
from shared.repositories.user_repository import UserRepository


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

        user = async_to_sync(UserRepository.get_by_id)(user_id_str)
        if not user:
            raise exceptions.AuthenticationFailed("User inactive or not found")

        user.global_role = payload.get("global_role") or payload.get("role")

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
