from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from attachments.services import EntityAttachmentService
from authentication.serializers import SimpleMessageResponseSerializer
from devboard_issue_tracker.config import settings
from projects.serializers import (
    PaginatedProjectListSerializer,
    PaginatedProjectMembersSerializer,
    ProjectCreateSerializer,
    ProjectDetailSerializer,
    ProjectMemberAddSerializer,
    ProjectMemberUpdateRoleSerializer,
    ProjectShortInfoSerializer,
    ProjectUpdateSerializer,
    TransferProjectOwnershipSerializer,
)
from projects.services import ProjectService
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanDeleteProject,
    CanEditProject,
    CanManageProjectMembers,
    CanTransferProjectOwnership,
    CanViewProject,
)
from shared.permissions.team_permissions import CanCreateProject, CanViewTeam
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer
from shared.services.logging import logger
from shared.services.reconciliation import execute_soft_delete_with_retry
from shared.services.service_retry import call_service_with_retry


class ProjectsView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="projects_list",
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedProjectListSerializer},
    )
    async def get(self, request, format=None):
        """List all projects accessible by current user."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        projects, total = await ProjectRepository.get_projects_by_user_id(
            user_id=str(request.user.id), limit=limit, offset=offset
        )

        serializer = PaginatedProjectListSerializer(
            PaginatedResult(items=projects, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data)


class SingleProjectInTeamView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanCreateProject]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewTeam]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        request=ProjectCreateSerializer,
        responses={201: ProjectShortInfoSerializer},
    )
    async def post(self, request, team_id, format=None):
        """User creates a project inside a team."""
        serializer = ProjectCreateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        team = await TeamRepository.get_by_id(team_id)
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            project = await ProjectRepository.create_project(
                data=serializer.validated_data,
                team_id=team_id,
                creator_user=request.user,
            )
        except IntegrityError:
            return Response(
                {"key": "A project with this key already exists in this team."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ProjectShortInfoSerializer(project).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedProjectListSerializer},
    )
    async def get(self, request, team_id, format=None):
        """List projects belonging to a specific team."""
        team = await TeamRepository.get_by_id(team_id)
        if not team:
            return Response(
                {"message": "Team not found"}, status=status.HTTP_404_NOT_FOUND
            )

        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        projects, total = await ProjectRepository.get_projects_by_team_id_paginated(
            team_id=team_id, limit=limit, offset=offset
        )

        serializer = PaginatedProjectListSerializer(
            PaginatedResult(items=projects, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data)


class SingleProjectView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "PUT":
            permission_classes = [IsAuthenticated, CanEditProject]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewProject]
        elif self.request.method == "DELETE":
            permission_classes = [IsAuthenticated, CanDeleteProject]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        responses={200: ProjectDetailSerializer},
    )
    async def get(self, request, project_id, format=None):
        """Fetch project details."""
        project = await ProjectRepository.get_by_id(project_id, with_attachments=True)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectDetailSerializer(project)
        return Response(serializer.data)

    @extend_schema(
        request=ProjectUpdateSerializer,
        responses={200: ProjectShortInfoSerializer},
    )
    async def put(self, request, project_id, format=None):
        """Update project name, description"""
        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectUpdateSerializer(project, data=request.data, partial=True)

        if await sync_to_async(serializer.is_valid)():
            await sync_to_async(serializer.save)()
            return Response(
                ProjectShortInfoSerializer(project).data, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={204: None, 400: dict, 404: dict, 502: dict},
    )
    async def delete(self, request, project_id, format=None):
        """Delete a project and cleanup attachments & integrations."""
        project = await ProjectRepository.get_project_and_project_members(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        cleanup_data, cleanup_status = await call_service_with_retry(
            base_url=settings.DEVBOARD_INTEGRATIONS_URL,
            endpoint=f"/api/internal/projects/{project_id}/cleanup",
            method="POST",
            max_retries=3,
        )

        if cleanup_status not in (status.HTTP_200_OK, status.HTTP_204_NO_CONTENT):
            logger.error(
                "Integrations cleanup failed for project_id %s after retries. Aborting deletion: %s",
                project_id,
                cleanup_data,
            )
            return Response(
                {
                    "message": "Failed to clean up project integrations (webhooks/channels). Project deletion aborted."
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        deleted, file_ids = await execute_soft_delete_with_retry(
            ProjectRepository.soft_delete_project,
            project_id=project_id,
            entity_type="project",
            entity_id=project_id,
        )

        if not deleted:
            return Response(
                {"message": "Could not delete the project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if file_ids:
            await EntityAttachmentService.bulk_delete_files(file_ids)

        return Response(status=status.HTTP_204_NO_CONTENT)


class MembersView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewProject]
        elif self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanManageProjectMembers]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedProjectMembersSerializer},
    )
    async def get(self, request, project_id, format=None):
        """List project members and roles with pagination"""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        (
            project,
            memberships,
            total,
        ) = await ProjectRepository.get_project_members_paginated(
            project_id, limit=limit, offset=offset
        )

        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = PaginatedProjectMembersSerializer(
            PaginatedResult(items=memberships, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=ProjectMemberAddSerializer,
        responses={201: SimpleMessageResponseSerializer},
    )
    async def post(self, request, project_id, format=None):
        """Assign team member to project (project_admin/contributor/viewer)"""
        serializer = ProjectMemberAddSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await ProjectService.add_member_to_project(
            inviter=request.user,
            project_id=project_id,
            email=serializer.validated_data["email"],
            role=serializer.validated_data["role"],
        )

        return Response(
            {"message": "Project member added successfully"},
            status=status.HTTP_201_CREATED,
        )


class ProjectMemberView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["PUT", "DELETE"]:
            permission_classes = [IsAuthenticated, CanManageProjectMembers]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, project_id, user_id, format=None):
        """Delete member from project. Owner cannot be removed from the project."""
        await ProjectService.remove_member_from_project(
            project_id=project_id, user_id=user_id
        )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        operation_id="projects_members_update_role",
        request=ProjectMemberUpdateRoleSerializer,
        responses={200: dict},
    )
    async def put(self, request, project_id, user_id, format=None):
        """Update user's project role (project_admin/contributor/viewer)"""
        serializer = ProjectMemberUpdateRoleSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await ProjectService.update_project_member_role(
            project_id=project_id,
            user_id=user_id,
            role=serializer.validated_data["role"],
        )

        return Response(
            {"message": "Project member role updated successfully"},
            status=status.HTTP_200_OK,
        )


class ProjectTransferOwnershipView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanTransferProjectOwnership]

    @extend_schema(
        operation_id="projects_transfer_ownership",
        request=TransferProjectOwnershipSerializer,
        responses={200: dict},
    )
    async def post(self, request, project_id, format=None):
        """Transfer project owner role, done by project owner/team owner/super admin"""

        """
        NOTE :The user role is validated with the project transfer ownership permission 
        class that allows only the super admin, team owner and project owner to call 
        this route.
        """
        serializer = TransferProjectOwnershipSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        await ProjectService.transfer_project_ownership(
            project_id=str(project_id),
            new_owner_id=str(serializer.validated_data["new_owner_id"]),
            role=serializer.validated_data["role"],
        )

        return Response(
            {"message": "Project owner role transferred successfully"},
            status=status.HTTP_200_OK,
        )
