from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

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

from shared.async_views import AsyncAPIView 

class UserListView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserListSerializer(many=True)},
    )
    async def get(self, request, format=None):
        """List all active users"""
        users_queryset = await UserRepository.get_all_active()
        users = [user async for user in users_queryset]
        serializer = UserListSerializer(users, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=AdminCreateUserSerializer,
        responses={201: UserCreateSerializer},
    )
    async def post(self, request, format=None):
        """Admin creates a new user in Auth API and syncs to Core DB with rollback handling."""
        serializer = AdminCreateUserSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        validated_data = serializer.validated_data

        existing_user = await UserRepository.get_by_email(validated_data.get("email"))
        if existing_user:
            return Response(
                {"message": "User already exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = await ServiceClient.post(
            settings.DEVBOARD_AUTH_URL,
            "/api/auth/create",
            data=validated_data,
            headers=headers,
        )

        if status_code in [status.HTTP_200_OK, status.HTTP_201_CREATED]:
            user_id = data.get("user_id") or data.get("id")

            if user_id:
                local_user_data = validated_data.copy()
                local_user_data.pop("global_role", None)
                local_user_data["id"] = user_id

                create_serializer = UserCreateSerializer(data=local_user_data)

                local_creation_success = False
                error_response = {}

                if await sync_to_async(create_serializer.is_valid)():
                    try:
                        await sync_to_async(create_serializer.save)()
                        local_creation_success = True
                    except IntegrityError:
                        # Catches DB-level conflicts
                        error_response = {
                            "message": "Failed due to a database conflict."
                        }
                    except Exception as e:
                        # Catches any unexpected ORM exceptions
                        error_response = {
                            "message": f"Database creation failed: {str(e)}"
                        }
                else:
                    error_response = create_serializer.errors

                # ROLLBACK
                if not local_creation_success:
                    internal_headers = {
                        "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
                    }
                    await ServiceClient.delete(
                        settings.DEVBOARD_AUTH_URL,
                        f"/api/auth/internal/rollback/{user_id}",
                        headers=internal_headers,
                    )
                    return Response(error_response, status=status.HTTP_400_BAD_REQUEST)

        return Response(data, status=status_code)


class UserView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserDetailSerializer},
    )
    async def get(self, request, user_id, format=None):
        """Retrieve a user by ID"""
        user = await UserRepository.get_by_id(user_id)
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
    async def put(self, request, user_id, format=None):
        """Update a user"""
        user = await UserRepository.get_by_id(user_id)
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
        if await sync_to_async(serializer.is_valid)():
            await sync_to_async(serializer.save)()
            return Response(UserDetailSerializer(user).data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={200: MessageResponseSerializer},
    )
    async def delete(self, request, user_id, format=None):
        """Deletes a user and revokes all active sessions. Target user deleting their
        own account and Super Admin deleting any user."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        data, status_code = await ServiceClient.delete(
            settings.DEVBOARD_AUTH_URL,
            f"/api/auth/delete/{user_id}",
            headers=headers,
        )

        if status_code == status.HTTP_200_OK:
            await UserRepository.soft_delete(user)
            return Response(
                {"message": "User deleted successfully"},
                status=status.HTTP_200_OK,
            )

        return Response(data, status=status_code)
