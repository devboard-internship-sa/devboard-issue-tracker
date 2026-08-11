from asgiref.sync import async_to_sync
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.serializers import (
    AuthLoginSerializer,
    AuthRegisterSerializer,
    MessageResponseSerializer,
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
                    create_serializer.save()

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