from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import CanManageSprint, CanViewProject
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from sprints.models import SprintStatus
from sprints.serializers import SprintCreateUpdateSerializer, SprintResponseSerializer


class ProjectsSprintsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanManageSprint]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewProject]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        operation_id="projects_sprints_create",
        request=SprintCreateUpdateSerializer,
        responses={201: dict},
    )
    async def post(self, request, project_id, format=None):
        """User creates a sprint inside a project"""
        serializer = SprintCreateUpdateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        project = await ProjectRepository.get_project_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        sprint = await SprintRepository.create(
            project_id=project_id,
            data=serializer.validated_data,
            created_by=request.user,
        )

        return Response(
            {"message": "Sprint created successfully", "sprint_id": sprint.id},
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                enum=[s.value for s in SprintStatus],
            ),
        ],
        responses={200: SprintResponseSerializer(many=True)},
    )
    async def get(self, request, project_id, format=None):
        """List all sprints in a project, optionally filtered by status."""
        status_filter = request.query_params.get("status")

        if status_filter and status_filter not in SprintStatus.values:
            return Response(
                {
                    "status": f"Invalid status '{status_filter}'. Allowed choices: {SprintStatus.values}"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        sprints = await SprintRepository.get_sprints_by_project_id(
            project_id=project_id, status=status_filter
        )

        serializer = SprintResponseSerializer(sprints, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
