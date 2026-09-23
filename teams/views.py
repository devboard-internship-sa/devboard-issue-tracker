from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.services import EntityAttachmentService
from authentication.serializers import SimpleMessageResponseSerializer
from devboard_issue_tracker.config import settings
from shared.async_views import AsyncAPIView
from shared.permissions.team_permissions import (
    CanDeleteTeam,
    CanEditTeam,
    CanManageTeamMembers,
    CanTransferTeamOwnership,
    CanViewTeam,
)
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer
from shared.services.logging import logger
from shared.services.reconciliation import execute_soft_delete_with_retry
from shared.services.service_retry import call_service_with_retry
from teams.serializers import (
    PaginatedTeamListSerializer,
    PaginatedTeamMembersSerializer,
    TeamCreateSerializer,
    TeamDetailSerializer,
    TeamMemberAddSerializer,
    TeamMemberUpdateRoleSerializer,
    TeamShortInfoSerializer,
    TeamUpdateSerializer,
    TransferTeamOwnershipSerializer,
)
from teams.services import TeamService


class TeamsView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=TeamCreateSerializer,
        responses={201: TeamShortInfoSerializer},
    )
    async def post(self, request, format=None):
        """User creates a team."""
        serializer = TeamCreateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        team = await TeamService.create_team_for_user(
            name=serializer.validated_data["name"],
            creator_user=request.user,
        )

        return Response(
            TeamShortInfoSerializer(team).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        operation_id="teams_list",
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedTeamListSerializer},
    )
    async def get(self, request, format=None):
        """List teams the current user belongs to."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        teams, total = await TeamRepository.get_teams_by_user_id(
            user_id=str(request.user.id),
            limit=limit,
            offset=offset,
        )

        serializer = PaginatedTeamListSerializer(
            PaginatedResult(items=teams, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data)


class SingleTeamView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewTeam]
        elif self.request.method == "PUT":
            permission_classes = [IsAuthenticated, CanEditTeam]
        elif self.request.method == "DELETE":
            permission_classes = [IsAuthenticated, CanDeleteTeam]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        responses={200: TeamDetailSerializer},
    )
    async def get(self, request, team_id, format=None):
        """Retrieve a team by ID"""
        team = await TeamRepository.get_by_id(team_id, with_attachments=True)
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = TeamDetailSerializer(team)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=TeamUpdateSerializer,
        responses={200: TeamShortInfoSerializer},
    )
    async def put(self, request, team_id, format=None):
        """Update team name"""
        team = await TeamRepository.get_by_id(team_id)
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = TeamUpdateSerializer(team, data=request.data, partial=True)

        if await sync_to_async(serializer.is_valid)():
            await sync_to_async(serializer.save)()
            return Response(
                TeamShortInfoSerializer(team).data, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={
            204: None,
            404: dict,
            502: dict,
        },
    )
    async def delete(self, request, team_id, format=None):
        """Soft delete a team and cascade to child projects."""
        team = await TeamRepository.get_by_id(team_id)
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )

        active_projects = await ProjectRepository.get_projects_by_team_id(team_id, True)
        active_project_ids = [str(project.id) for project in active_projects]

        if active_project_ids:
            cleanup_data, cleanup_status = await call_service_with_retry(
                base_url=settings.DEVBOARD_INTEGRATIONS_URL,
                endpoint="/api/internal/projects/cleanup",
                method="POST",
                data={"project_ids": active_project_ids},
                max_retries=3,
            )

            if cleanup_status not in (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT):
                logger.error(
                    "Integrations cleanup failed for team_id %s, project_ids %s after retries. Aborting deletion: %s",
                    team_id,
                    active_project_ids,
                    cleanup_data,
                )
                return Response(
                    {
                        "message": "Failed to clean up team project integrations (webhooks/channels). Team deletion aborted."
                    },
                    status=status.HTTP_502_BAD_GATEWAY,
                )

        deleted, file_ids = await execute_soft_delete_with_retry(
            TeamRepository.soft_delete_team,
            team_id=team_id,
            entity_type="team",
            entity_id=team_id,
        )

        deleted, file_ids = await TeamRepository.soft_delete_team(team_id=team_id)

        if not deleted:
            return Response(
                {"message": "Could not delete the team."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if file_ids:
            await EntityAttachmentService.bulk_delete_files(file_ids)

        return Response(status=status.HTTP_204_NO_CONTENT)


class MembersView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewTeam]
        elif self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanManageTeamMembers]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        request=TeamMemberAddSerializer,
        responses={201: SimpleMessageResponseSerializer},
    )
    async def post(self, request, team_id, format=None):
        """Add user to team (Default role: member). Options: admin, member"""
        serializer = TeamMemberAddSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await TeamService.add_member_to_team(
            inviter=request.user,
            team_id=team_id,
            email=serializer.validated_data["email"],
            role=serializer.validated_data["role"],
        )

        return Response(
            {"message": "Team member added successfully"},
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedTeamMembersSerializer},
    )
    async def get(self, request, team_id, format=None):
        """List team members with pagination."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        team, memberships, total = await TeamRepository.get_team_and_team_members(
            team_id, limit=limit, offset=offset
        )
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = PaginatedTeamMembersSerializer(
            PaginatedResult(items=memberships, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class TeamMemberView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "PUT":
            permission_classes = [IsAuthenticated, CanManageTeamMembers]
        elif self.request.method == "DELETE":
            permission_classes = [IsAuthenticated, CanManageTeamMembers]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, team_id, user_id, format=None):
        """Delete member from team. Owner cannot be removed from the team."""
        await TeamService.remove_member_from_team(team_id=team_id, user_id=user_id)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        request=TeamMemberUpdateRoleSerializer,
        responses={200: SimpleMessageResponseSerializer},
    )
    async def put(self, request, team_id, user_id, format=None):
        """Update local team role (admin/member)"""
        serializer = TeamMemberUpdateRoleSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await TeamService.update_team_member_role(
            team_id=team_id, user_id=user_id, role=serializer.validated_data["role"]
        )

        return Response(
            {"message": "Team member role updated successfully"},
            status=status.HTTP_200_OK,
        )


class TransferOwnershipView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanTransferTeamOwnership]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        operation_id="teams_transfer_ownership",
        request=TransferTeamOwnershipSerializer,
        responses={200: SimpleMessageResponseSerializer},
    )
    async def post(self, request, team_id, format=None):
        """Transfer team owner role (Owner or app super admin)"""
        serializer = TransferTeamOwnershipSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await TeamService.transfer_team_ownership(
            team_id=team_id,
            current_user=request.user,
            new_owner_id=serializer.validated_data["new_owner_id"],
            role=serializer.validated_data["role"],
        )

        return Response(
            {"message": "Team owner role transferred successfully"},
            status=status.HTTP_200_OK,
        )
