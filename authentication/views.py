import uuid

from asgiref.sync import async_to_sync
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.serializers import (
    AuthLoginSerializer,
    AuthRegisterSerializer,
    ChangePasswordRequestSerializer,
    EmailValidationRequestSerializer,
    MessageResponseSerializer,
    PasswordResetConfirmRequestSerializer,
    PasswordResetRequestSerializer,
    PasswordResetResponseSerializer,
    RefreshRequestSerializer,
    RefreshTokenResponseSerializer,
    TokenResponseSerializer,
)
from devboard_issue_tracker.config import settings
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient
from users.serializers import UserCreateSerializer


class RegisterProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=AuthRegisterSerializer,
        responses={201: MessageResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Register a new user and sends a validation email."""
        serializer = AuthRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data

        existing_user = UserRepository.get_by_email(validated_data.get("email"))
        if existing_user:
            return Response(
                {"message": "User with this email already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/register",
            data=validated_data,
        )

        if status_code == status.HTTP_201_CREATED:
            user_id = data.get("user_id") or data.get("id")

            if user_id:
                local_user_data = {**validated_data, "id": user_id}

                create_serializer = UserCreateSerializer(data=local_user_data)
                if create_serializer.is_valid():
                    try:
                        create_serializer.save()
                    except IntegrityError:
                        return Response(
                            {
                                "message": "A user with this phone number or email already exists."
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

        return Response(data, status=status_code)


class LoginProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=AuthLoginSerializer,
        responses={200: TokenResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Authenticate user credentials and return access and refresh tokens."""
        serializer = AuthLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/login",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class RefreshTokenProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: RefreshTokenResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Validate an active refresh token and issue a new access token."""
        serializer = RefreshRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/refresh",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class LogoutTokenProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: MessageResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Revoke the provided refresh token to invalidate the single user session."""
        serializer = RefreshRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/logout",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class LogoutAllTokenProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=RefreshRequestSerializer,
        responses={200: MessageResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Revoke all active refresh tokens associated with the user account."""
        serializer = RefreshRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/logout/all",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class ValidateEmailProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=EmailValidationRequestSerializer,
        responses={200: PasswordResetResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Verify email validation token and revoke existing user sessions."""
        serializer = EmailValidationRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/email/validate",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class ResendEmailValidtionProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={200: PasswordResetResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Verify email validation token and revoke existing user sessions."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/email/resend-validation",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class ChangePasswordProxyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ChangePasswordRequestSerializer,
        responses={200: MessageResponseSerializer},
    )
    def post(self, request):
        """Changes the logged-in user's password and revokes all active sessions."""
        serializer = ChangePasswordRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        headers = {}
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/change",
            data=serializer.validated_data,
            headers=headers,
        )

        return Response(data, status=status_code)


class ResetPasswordProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetRequestSerializer,
        responses={200: PasswordResetResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Initiate password reset process by generating a token and emailing the user."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/reset",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class ResetPasswordConfirmProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=PasswordResetConfirmRequestSerializer,
        responses={200: PasswordResetResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Initiate password reset process by generating a token and emailing the user."""
        serializer = PasswordResetConfirmRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/password/reset-confirm",
            data=serializer.validated_data,
        )

        return Response(data, status=status_code)


class DeleteUserProxyView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: MessageResponseSerializer},
    )
    def post(self, request, user_id: uuid.UUID):
        """Deletes a user and revokes all active sessions. Target user deleting their
        own account and Super Admin deleting any user."""
        headers = {}
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = async_to_sync(ServiceClient.delete)(
            settings.DEVBOARD_AUTH_URL,
            f"/api/auth/delete/{user_id}",
            headers=headers,
        )

        if status_code == status.HTTP_200_OK:
            local_user = UserRepository.get_by_id(user_id)
            if local_user:
                UserRepository.soft_delete(local_user)

        return Response(data, status=status_code)
