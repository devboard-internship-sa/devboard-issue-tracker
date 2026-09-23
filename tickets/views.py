from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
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
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer
from tickets.models import TicketType
from tickets.serializers import (
    PaginatedTicketListSerializer,
    PaginatedTicketMinimalSerializer,
    TicketBulkUpdateSerializer,
    TicketCreateUpdateSerializer,
    TicketListQuerySerializer,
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
        parameters=[TicketListQuerySerializer],
        responses={200: PaginatedTicketListSerializer},
    )
    async def get(self, request, project_id, format=None):
        """List tickets in a project, optionally filtered by type, status, priority, assignee, parent, or sprint."""
        serializer = TicketListQuerySerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        tickets, total = await TicketService.list_filtered_tickets(
            project_id=project_id,
            filters=serializer.validated_data,
        )

        limit = serializer.validated_data["limit"]
        offset = serializer.validated_data["offset"]

        response_serializer = PaginatedTicketListSerializer(
            PaginatedResult(items=tickets, total=total, limit=limit, offset=offset)
        )
        return Response(response_serializer.data, status=status.HTTP_200_OK)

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
                actor=request.user,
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

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedTicketListSerializer},
    )
    async def get(self, request, project_id, format=None):
        """List unassigned backlog tickets."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            return Response(
                {"message": "Project not found."}, status=status.HTTP_404_NOT_FOUND
            )

        tickets, total = await TicketRepository.get_backlog_tickets(
            project_id=project_id, limit=limit, offset=offset
        )

        serializer = PaginatedTicketListSerializer(
            PaginatedResult(items=tickets, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProjectTicketsBoardView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedTicketMinimalSerializer},
    )
    async def get(self, request, project_id, format=None):
        """List board view for the active sprint."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            return Response(
                {"message": "Project not found."}, status=status.HTTP_404_NOT_FOUND
            )

        tickets, total = await TicketRepository.get_active_sprint_tickets(
            project_id=project_id, limit=limit, offset=offset
        )

        serializer = PaginatedTicketMinimalSerializer(
            PaginatedResult(items=tickets, total=total, limit=limit, offset=offset)
        )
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
        serializer = TicketCreateUpdateSerializer(data=request.data, partial=True)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            ticket = await TicketService.update_ticket(
                ticket_id=ticket_id,
                data=serializer.validated_data,
                user=request.user,
            )
        except ValidationError as e:
            error_data = e.message_dict if hasattr(e, "message_dict") else e.messages
            return Response(error_data, status=status.HTTP_400_BAD_REQUEST)

        except ValueError as e:
            return Response({"message": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(TicketMinimalSerializer(ticket).data, status=status.HTTP_200_OK)

    @extend_schema(
        responses={204: None},
    )
    async def delete(self, request, ticket_id, format=None):
        """Soft delete a ticket by ID."""
        try:
            await TicketService.soft_delete_ticket(
                ticket_id=ticket_id,
                actor=request.user,
            )
        except NotFound as e:
            return Response(e.detail, status=status.HTTP_404_NOT_FOUND)
        except ValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)

        return Response(status=status.HTTP_204_NO_CONTENT)


class TicketsChildrenView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedTicketMinimalSerializer},
    )
    async def get(self, request, ticket_id, format=None):
        """List all subtasks or stories under this parent/epic."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        parent = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=True)
        if not parent:
            return Response(
                {"message": "Parent not found."}, status=status.HTTP_404_NOT_FOUND
            )

        if parent.type == TicketType.SUBTASK:
            serializer = PaginatedTicketMinimalSerializer(
                PaginatedResult(items=[], total=0, limit=limit, offset=offset)
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        tickets, total = await TicketRepository.get_filtered_tickets(
            project_id=parent.project_id,
            parent_id=ticket_id,
            limit=limit,
            offset=offset,
        )

        serializer = PaginatedTicketMinimalSerializer(
            PaginatedResult(items=tickets, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
