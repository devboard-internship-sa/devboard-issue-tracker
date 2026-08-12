from asgiref.sync import async_to_sync
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.serializers import MessageResponseSerializer
from devboard_issue_tracker.config import settings
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient
from users.serializers import (
    AdminCreateUserSerializer,
    UserCreateSerializer,
    UserDetailSerializer,
    UserListSerializer,
    UserUpdateSerializer,
)


class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserListSerializer(many=True)},
    )
    def get(self, request, format=None):
        """List all active users"""
        users = UserRepository.get_all_active()
        serializer = UserListSerializer(users, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=AdminCreateUserSerializer,
        responses={201: UserCreateSerializer},
    )
    def post(self, request, format=None):
        """Admin creates a new user."""
        serializer = AdminCreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data

        existing_user = UserRepository.get_by_email(validated_data.get("email"))
        if existing_user:
            return Response(
                {"message": "User already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        headers = {}
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = async_to_sync(ServiceClient.post)(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/create",
            data=validated_data,
            headers=headers,
        )

        if status_code == status.HTTP_200_OK:
            user_id = data.get("user_id") or data.get("id")

            if user_id:
                local_user_data = validated_data.copy()
                local_user_data.pop("global_role", None)
                local_user_data["id"] = user_id

                create_serializer = UserCreateSerializer(data=local_user_data)
                if create_serializer.is_valid():
                    create_serializer.save()
                else:
                    return Response(
                        create_serializer.errors, status=status.HTTP_400_BAD_REQUEST
                    )

        return Response(data, status=status_code)


class UserView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserDetailSerializer},
    )
    def get(self, request, user_id, format=None):
        """Retrieve a user by ID"""
        user = UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = UserDetailSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=UserUpdateSerializer,
        responses={200: UserDetailSerializer},
    )
    def put(self, request, user_id, format=None):
        """Update a user"""
        user = UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        is_self = str(request.user.id) == str(user_id)
        is_superadmin = getattr(request.user, "global_role", None) == "super_admin"

        if not (is_self or is_superadmin):
            return Response(
                {"message": "You do not have permission to edit this profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UserDetailSerializer(user).data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={200: MessageResponseSerializer},
    )
    def delete(self, request, user_id, format=None):
        """Deletes a user and revokes all active sessions. Target user deleting their
        own account and Super Admin deleting any user."""
        user = UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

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
            UserRepository.soft_delete(user)
            return Response(
                {"message": "User deleted successfully"},
                status=status.HTTP_200_OK,
            )

        return Response(data, status=status_code)
