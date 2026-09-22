from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from authentication.serializers import (
    AuthLoginSerializer,
    AuthRegisterSerializer,
    ChangePasswordRequestSerializer,
    EmailValidationRequestSerializer,
    MessageResponseSerializer,
    PasswordResetConfirmRequestSerializer,
    PasswordResetRequestSerializer,
    RefreshRequestSerializer,
    RefreshTokenResponseSerializer,
    SimpleMessageResponseSerializer,
    TokenResponseSerializer,
)
from devboard_issue_tracker.config import settings
from shared.async_views import AsyncAPIView
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient
from shared.services.user_sync import create_local_user_with_rollback


class RegisterProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=AuthRegisterSerializer,
        responses={201: MessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Register a new user and sends a validation email."""
        serializer = AuthRegisterSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data

        if await UserRepository.get_by_email(validated_data.get("email")):
            return Response(
                {"message": "User already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        username = validated_data.get("username")
        if username and await UserRepository.exists_by_username(username):
            return Response(
                {"message": "Username already taken."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/register",
            data=validated_data,
            headers=internal_headers,
        )

        if status_code in [status.HTTP_200_OK, status.HTTP_201_CREATED]:
            user_id = data.get("user_id") or data.get("id")

            if user_id:
                local_user_data = {**validated_data, "id": user_id}

                success, failure_response = await create_local_user_with_rollback(
                    user_id=user_id, local_user_data=local_user_data
                )
                if not success:
                    return failure_response

        return Response(data, status=status_code)


class LoginProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=AuthLoginSerializer,
        responses={200: TokenResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Authenticate user credentials and return access and refresh tokens."""
        serializer = AuthLoginSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/login",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class RefreshTokenProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: RefreshTokenResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """
        Validate an active refresh token, revoke it, and issue new access
        & refresh tokens.
        """
        serializer = RefreshRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/refresh",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class LogoutTokenProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: MessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Revoke the provided refresh token to invalidate the single user session."""
        serializer = RefreshRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/logout",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class LogoutAllTokenProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: MessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Revoke all active refresh tokens associated with the user account."""
        serializer = RefreshRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/logout/all",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class ValidateEmailProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=EmailValidationRequestSerializer,
        responses={200: SimpleMessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Verify email validation token and revoke existing user sessions."""
        serializer = EmailValidationRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/email/validate",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        if status_code == status.HTTP_200_OK and data and "user_id" in data:
            user_id = data["user_id"]
            await UserRepository.validate_user(user_id=user_id)

        return Response(data, status=status_code)


class ResendEmailValidationProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={200: SimpleMessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Resends a validation email to an unvalidated user account."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/email/resend-validation",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class ChangePasswordProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ChangePasswordRequestSerializer,
        responses={200: MessageResponseSerializer},
    )
    async def post(self, request):
        """Changes the logged-in user's password and revokes all active sessions."""
        serializer = ChangePasswordRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/change",
            data=serializer.validated_data,
            headers=headers,
        )

        return Response(data, status=status_code)


class ResetPasswordProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={200: SimpleMessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Initiate password reset process by generating a token and emailing the user."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/reset",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)


class ResetPasswordConfirmProxyView(AsyncAPIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetConfirmRequestSerializer,
        responses={200: SimpleMessageResponseSerializer},
        auth=[],
    )
    async def post(self, request):
        """Verify reset token, update password, and revoke existing user sessions."""
        serializer = PasswordResetConfirmRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/reset-confirm",
            data=serializer.validated_data,
            headers=internal_headers,
        )

        return Response(data, status=status_code)
