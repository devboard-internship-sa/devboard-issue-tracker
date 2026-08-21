from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanManageProjectTickets,
    CanViewProject,
)
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.ticket_repository import TicketRepository
from tickets.models import TicketPriority, TicketStatus, TicketType
from tickets.serializers import (
    TicketBulkUpdateSerializer,
    TicketCreateUpdateSerializer,
    TicketListSerializer,
    TicketMinimalSerializer,
)
from tickets.services import TicketService


class ProjectTicketsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["GET"]:
            permission_classes = [IsAuthenticated, CanViewProject]
        elif self.request.method in ["POST", "PUT"]:
            permission_classes = [IsAuthenticated, CanManageProjectTickets]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        request=TicketCreateUpdateSerializer, responses={201: TicketMinimalSerializer}
    )
    async def post(self, request, project_id, format=None):
        """User creates a ticket inside a project."""
        serializer = TicketCreateUpdateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            ticket = await TicketService.create_ticket(
                project_id=project_id,
                user=request.user,
                data=serializer.validated_data,
            )
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response({"message": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            TicketMinimalSerializer(ticket).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="type",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                enum=TicketType.values,
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                enum=TicketStatus.values,
            ),
            OpenApiParameter(
                name="priority",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                enum=TicketPriority.values,
            ),
            OpenApiParameter(
                name="assignee_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
            ),
            OpenApiParameter(
                name="sprint_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
            ),
            OpenApiParameter(
                name="parent_id",
                type=OpenApiTypes.UUID,
                location=OpenApiParameter.QUERY,
                required=False,
            ),
        ],
        responses={200: TicketListSerializer(many=True)},
    )
    async def get(self, request, project_id, format=None):
        """List all tickets in a project, optionally filtered by type,
        status, priority, assignee, parent, or sprint."""

        data = request.query_params.dict()
        try:
            tickets = await TicketService.list_filtered_tickets(
                project_id=project_id, data=data
            )
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        serializer = TicketListSerializer(tickets, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=TicketBulkUpdateSerializer,
        responses={200: TicketMinimalSerializer(many=True)},
    )
    async def put(self, request, project_id, format=None):
        """Bulk update sprint, status, or assignee."""
        serializer = TicketBulkUpdateSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            updated_tickets = await TicketService.bulk_update_tickets(
                project_id=project_id,
                data=serializer.validated_data,
            )
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            TicketMinimalSerializer(updated_tickets, many=True).data,
            status=status.HTTP_200_OK,
        )


class ProjectTicketsBacklogView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(responses={200: TicketListSerializer(many=True)})
    async def get(self, request, project_id, format=None):
        """List unassigned backlog tickets."""
        project = await ProjectRepository.get_project_by_id(project_id=project_id)
        if not project:
            return Response(
                {"message": "Project not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        tickets = await TicketRepository.get_backlog_tickets(project_id=project_id)
        serializer = TicketListSerializer(tickets, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProjectTicketsBoardView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(responses={200: TicketMinimalSerializer(many=True)})
    async def get(self, request, project_id, format=None):
        """List board view for the active sprint."""
        project = await ProjectRepository.get_project_by_id(project_id=project_id)
        if not project:
            return Response(
                {"message": "Project not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        tickets = await TicketRepository.get_active_sprint_tickets(
            project_id=project_id
        )

        serializer = TicketMinimalSerializer(tickets, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TicketsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["GET"]:
            permission_classes = [IsAuthenticated, CanViewProject]
        elif self.request.method in ["PUT", "DELETE"]:
            permission_classes = [IsAuthenticated, CanManageProjectTickets]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(responses={200: TicketListSerializer})
    async def get(self, request, ticket_id, format=None):
        """Fetch ticket details by ID."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not ticket:
            return Response(
                {"message": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = TicketListSerializer(ticket)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=TicketCreateUpdateSerializer,
        responses={200: TicketMinimalSerializer},
    )
    async def put(self, request, ticket_id, format=None):
        """Update ticket info."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not ticket:
            return Response(
                {"message": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = TicketCreateUpdateSerializer(
            ticket, data=request.data, partial=True
        )

        if await sync_to_async(serializer.is_valid)():
            try:
                await sync_to_async(serializer.save)()
            except ValidationError as e:
                error_data = (
                    e.message_dict if hasattr(e, "message_dict") else e.messages
                )
                return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

            return Response(
                TicketMinimalSerializer(ticket).data, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, ticket_id, format=None):
        """Soft delete a ticket by ID."""
        try:
            await TicketService.soft_delete_ticket(ticket_id=ticket_id)
        except NotFound as e:
            return Response(e.detail, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)

        return Response(status=status.HTTP_204_NO_CONTENT)


class TicketsChildrenView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(responses={200: TicketMinimalSerializer(many=True)})
    async def get(self, request, ticket_id, format=None):
        """List all subtasks or stories under this parent/epic."""
        parent = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not parent:
            return Response(
                {"message": "Parent not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if parent.type == TicketType.SUBTASK:
            return Response([], status=status.HTTP_200_OK)

        tickets = await TicketRepository.get_filtered_tickets(
            project_id=parent.project_id,
            parent_id=ticket_id,
        )

        serializer = TicketMinimalSerializer(tickets, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
