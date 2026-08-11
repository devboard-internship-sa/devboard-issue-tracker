import uuid

from asgiref.sync import async_to_sync
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.serializers import (
    MessageResponseSerializer,
    UserRegisterSerializer,
)
from authentication.services.service_client import ServiceClient
from devboard_issue_tracker.config import settings
from users.repositories import UserRepository


class RegisterProxyView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        request=UserRegisterSerializer,
        responses={201: MessageResponseSerializer},
        auth=[],
    )
    def post(self, request):
        """Register a new user and sends a validation email."""
        serializer = UserRegisterSerializer(data=request.data)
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
                user_payload = {
                    "id": uuid.UUID(user_id),
                    "email": validated_data.get("email"),
                    "first_name": validated_data.get("first_name"),
                    "last_name": validated_data.get("last_name"),
                    "phone_number": validated_data.get("phone_number"),
                }

                UserRepository.create(user_payload)

        return Response(data, status=status_code)
