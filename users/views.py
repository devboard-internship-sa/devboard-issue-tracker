from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from authentication.serializers import MessageResponseSerializer
from devboard_issue_tracker.config import settings
from shared.async_views import AsyncAPIView
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.repositories.user_repository import UserRepository
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer
from shared.services.logging import logger
from shared.services.service_client import ServiceClient
from shared.services.user_sync import create_local_user_with_rollback
from users.models import UserRole
from users.serializers import (
    AdminCreateUserSerializer,
    PaginatedUserListSerializer,
    UserCreateSerializer,
    UserDetailSerializer,
    UserListSerializer,
    UserUpdateSerializer,
)


class UserListView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedUserListSerializer},
    )
    async def get(self, request, format=None):
        """List all active users. Super admin only."""
        if getattr(request.user, "global_role", None) != UserRole.SUPER_ADMIN:
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN,
            )

        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        users, total = await UserRepository.get_all_active(limit=limit, offset=offset)

        serializer = PaginatedUserListSerializer(
            PaginatedResult(items=users, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data)

    @extend_schema(
        request=AdminCreateUserSerializer,
        responses={201: UserCreateSerializer},
    )
    async def post(self, request, format=None):
        """Admin creates a new user in Auth API and syncs to Core DB with rollback handling."""
        if (
            not request.user
            or getattr(request.user, "global_role", None) != UserRole.SUPER_ADMIN
        ):
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AdminCreateUserSerializer(data=request.data)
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

                success, response = await create_local_user_with_rollback(
                    user_id=user_id, local_user_data=local_user_data
                )
                if success:
                    await UserRepository.validate_user(user_id=user_id)

                return response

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

        is_self = str(request.user.id) == str(user_id)
        is_superadmin = (
            getattr(request.user, "global_role", None) == UserRole.SUPER_ADMIN
        )

        if is_self or is_superadmin:
            serializer = UserDetailSerializer(user)
        else:
            serializer = UserListSerializer(user)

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
        is_superadmin = (
            getattr(request.user, "global_role", None) == UserRole.SUPER_ADMIN
        )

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
        """
        Deletes a user and revokes all active sessions. Target user deleting their
        own account and Super Admin deleting any user.
        Blocks deletion if the user is the owner of any active team or project.
        """
        user = await UserRepository.get_by_id(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        is_self = str(request.user.id) == str(user_id)
        is_superadmin = (
            getattr(request.user, "global_role", None) == UserRole.SUPER_ADMIN
        )

        if not (is_self or is_superadmin):
            return Response(
                {"message": "You do not have permission to delete this profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        owned_teams_count = await TeamRepository.get_owned_teams_count(str(user_id))
        if owned_teams_count > 0:
            return Response(
                {
                    "message": (
                        f"Cannot delete account. User is the owner of {owned_teams_count} team(s). "
                        "Please transfer ownership or delete the team(s) first."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        owned_projects_count = await ProjectRepository.get_user_owned_projects_count(
            user_id=str(user_id)
        )
        if owned_projects_count > 0:
            return Response(
                {
                    "message": (
                        f"Cannot delete account. User is the owner of {owned_projects_count} project(s). "
                        "Please transfer ownership or delete the project(s) first."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        auth_header = request.headers.get("Authorization")
        if auth_header:
            headers["Authorization"] = auth_header

        auth_data, auth_status = await ServiceClient.delete(
            settings.DEVBOARD_AUTH_URL,
            f"/api/auth/delete/{user_id}",
            headers=headers,
        )

        if auth_status not in (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT):
            return Response(auth_data, status=auth_status)

        notif_data, notif_status = await ServiceClient.delete(
            settings.DEVBOARD_INTEGRATIONS_URL,
            f"/api/users/{user_id}/notifications",
            headers=headers,
        )

        if notif_status not in (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT):
            logger.warning(
                "Failed to delete notifications in integrations service for user_id %s. "
                "Status %s, response: %s",
                user_id,
                notif_status,
                notif_data,
            )

        await TeamRepository.cleanup_user_memberships(str(user_id))
        await ProjectRepository.cleanup_user_memberships(str(user_id))

        await UserRepository.soft_delete(user)
        return Response(
            {"message": "User deleted successfully"},
            status=status.HTTP_200_OK,
        )
