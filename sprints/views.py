from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from integrations.dispatchers import SprintEventDispatcher, TicketEventDispatcher
from integrations.schemas import EventType, FieldChangePayload, TicketItemChangePayload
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

        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        sprint = await SprintRepository.create(
            project_id=project_id,
            data=serializer.validated_data,
            created_by=request.user,
        )

        sprint.project = project

        await SprintEventDispatcher.dispatch_sprint_event(
            sprint=sprint, actor=request.user, event_type=EventType.SPRINT_CREATED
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


class SprintsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["PUT", "DELETE"]:
            permission_classes = [IsAuthenticated, CanManageSprint]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewProject]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        responses={200: SprintResponseSerializer},
    )
    async def get(self, request, sprint_id, format=None):
        """Retrieve sprint details."""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return Response(
                {"message": "Sprint not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = SprintResponseSerializer(sprint)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=SprintCreateUpdateSerializer,
        responses={200: dict},
    )
    async def put(self, request, sprint_id, format=None):
        """Update sprint metadata (name, goal, dates)"""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return Response(
                {"message": "Sprint not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = SprintCreateUpdateSerializer(
            sprint, data=request.data, partial=True
        )

        if await sync_to_async(serializer.is_valid)():
            await sync_to_async(serializer.save)()
            return Response(
                {"message": "Sprint updated successfully", "sprint_id": sprint.id},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={200: dict},
    )
    async def delete(self, request, sprint_id, format=None):
        """Delete a sprint and release tickets to backlog."""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return Response(
                {"message": "Sprint not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        deleted = await SprintRepository.soft_delete_sprint(sprint_id=sprint_id)
        if not deleted:
            return Response(
                {"message": "Sprint not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        await SprintEventDispatcher.dispatch_sprint_event(
            sprint=sprint, actor=request.user, event_type=EventType.SPRINT_DELETED
        )

        return Response(
            {"message": "Sprint deleted successfully and tickets moved to backlog."},
            status=status.HTTP_200_OK,
        )


class SprintStartView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanManageSprint]

    @extend_schema(
        responses={200: dict},
    )
    async def post(self, request, sprint_id, format=None):
        """User starts sprint (sets status to active)"""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return Response(
                {"message": "Sprint not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if sprint.status != SprintStatus.PLANNED:
            return Response(
                {
                    "message": f"Cannot start sprint. Current status is '{sprint.status}' (must be planned)."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            await SprintRepository.update_sprint_status(
                sprint_id=sprint.id, status=SprintStatus.ACTIVE
            )
        except IntegrityError:
            return Response(
                {
                    "message": "Another sprint is already active in this project. "
                    "Complete it before starting a new one."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        await sprint.arefresh_from_db(fields=["status"])

        await SprintEventDispatcher.dispatch_sprint_event(
            sprint=sprint, actor=request.user, event_type=EventType.SPRINT_STARTED
        )
        return Response(
            {"message": "Sprint started successfully", "sprint_id": sprint.id},
            status=status.HTTP_200_OK,
        )


class SprintCompleteView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanManageSprint]

    @extend_schema(
        responses={200: dict},
    )
    async def post(self, request, sprint_id, format=None):
        """Complete sprint and rollover unfinished tickets to the backlog."""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint:
            return Response(
                {"message": "Sprint not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if sprint.status != SprintStatus.ACTIVE:
            return Response(
                {
                    "message": f"Cannot complete sprint. Current status is '{sprint.status}' (must be '{SprintStatus.ACTIVE}')."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        success, rolled_over_tickets = await SprintRepository.complete_sprint(
            sprint_id=sprint.id
        )

        if not success:
            return Response(
                {"message": "Failed to complete sprint."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        await sprint.arefresh_from_db(fields=["status"])

        # Dispatch SPRINT_COMPLETED event
        await SprintEventDispatcher.dispatch_sprint_event(
            sprint=sprint, actor=request.user, event_type=EventType.SPRINT_COMPLETED
        )

        # Dispatch TICKET_BULK_UPDATED event for rolled-over tickets (if any)
        if rolled_over_tickets:
            items = []
            project_key = sprint.project.key

            for ticket in rolled_over_tickets:
                ticket_changes = {
                    "sprint_id": FieldChangePayload(old=str(sprint_id), new=None)
                }

                items.append(
                    TicketItemChangePayload(
                        ticket_id=str(ticket.id),
                        ticket_key=f"{project_key}-{ticket.number}",
                        story_points=ticket.story_points,
                        created_at=ticket.created_at,
                        updated_at=ticket.updated_at,
                        closed_at=ticket.closed_at,
                        changes=ticket_changes,
                    )
                )

            await TicketEventDispatcher.dispatch_ticket_bulk_updated(
                project_id=sprint.project_id,
                actor=request.user,
                applied_updates={"sprint_id": None},
                items=items,
            )

        return Response(
            {
                "message": "Sprint completed successfully.",
                "sprint_id": sprint.id,
                "rolled_over_tickets_count": len(rolled_over_tickets),
            },
            status=status.HTTP_200_OK,
        )
