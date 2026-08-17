from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from projects.serializers import ProjectCreateSerializer, ProjectShortInfoSerializer
from shared.async_views import AsyncAPIView
from shared.permissions.team_permissions import CanCreateProject
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.team_repository import TeamRepository


class SingleProjectView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanCreateProject]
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

        team = await TeamRepository.get_team_by_id(team_id)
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
