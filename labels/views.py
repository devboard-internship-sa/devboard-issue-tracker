from asgiref.sync import sync_to_async
from django.db import IntegrityError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from integrations.dispatchers import LabelEventDispatcher
from integrations.schemas import EventType
from labels.serializers import (
    AttachLabelToTicket,
    LabelCreateUpdateSerializer,
    LabelResponseSerializer,
    PaginatedLabelListSerializer,
)
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import (
    CanManageProjectLabels,
    CanManageProjectTickets,
    CanViewProject,
)
from shared.repositories.label_repository import LabelRepository
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.ticket_repository import TicketRepository
from shared.schemas.pagination import PaginatedResult
from shared.serializers.pagination import PaginationQuerySerializer


class ProjectsLabelsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method == "POST":
            permission_classes = [IsAuthenticated, CanManageProjectLabels]
        elif self.request.method == "GET":
            permission_classes = [IsAuthenticated, CanViewProject]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        operation_id="projects_labels_create",
        request=LabelCreateUpdateSerializer,
        responses={201: LabelResponseSerializer},
    )
    async def post(self, request, project_id, format=None):
        """User creates a label inside a project"""
        serializer = LabelCreateUpdateSerializer(data=request.data)

        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        project = await ProjectRepository.get_by_id(project_id)
        if not project:
            return Response(
                {"message": "Project not found"}, status=status.HTTP_404_NOT_FOUND
            )

        try:
            label = await LabelRepository.create(
                project_id=project_id, data=serializer.validated_data
            )
        except IntegrityError:
            return Response(
                {"name": "A label with this name already exists in this project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            LabelResponseSerializer(label).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(
        parameters=[PaginationQuerySerializer],
        responses={200: PaginatedLabelListSerializer},
    )
    async def get(self, request, project_id, format=None):
        """List all labels in a project."""
        query_serializer = PaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(query_serializer.is_valid)():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]

        labels, total = await LabelRepository.get_labels_by_project_id(
            project_id=project_id, limit=limit, offset=offset
        )

        serializer = PaginatedLabelListSerializer(
            PaginatedResult(items=labels, total=total, limit=limit, offset=offset)
        )
        return Response(serializer.data)


class LabelsView(AsyncAPIView):
    def get_permissions(self):
        if self.request.method in ["PUT", "DELETE"]:
            permission_classes = [IsAuthenticated, CanManageProjectLabels]
        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    @extend_schema(
        request=LabelCreateUpdateSerializer,
        responses={200: LabelResponseSerializer},
    )
    async def put(self, request, label_id, format=None):
        """Update label name, color"""
        label = await LabelRepository.get_by_id(label_id=label_id)
        if not label:
            return Response(
                {"message": "Label not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = LabelCreateUpdateSerializer(label, data=request.data, partial=True)

        if await sync_to_async(serializer.is_valid)():
            try:
                await sync_to_async(serializer.save)()
            except IntegrityError:
                return Response(
                    {"name": "A label with this name already exists in this project."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return Response(
                LabelResponseSerializer(label).data, status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        responses={200: dict},
    )
    async def delete(self, request, label_id, format=None):
        """Delete a label"""
        label = await LabelRepository.get_by_id(label_id=label_id)
        if not label:
            return Response(
                {"message": "Label not found"}, status=status.HTTP_404_NOT_FOUND
            )

        deleted = await LabelRepository.delete(label_id=label_id)

        if deleted:
            return Response(
                {"message": "Label deleted successfully"},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"message": "Could not delete the label."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class TicketAddLabelView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanManageProjectTickets]

    @extend_schema(request=AttachLabelToTicket, responses={204: None})
    async def post(self, request, ticket_id, format=None):
        """Attach a label to a ticket."""
        serializer = AttachLabelToTicket(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not ticket:
            return Response(
                {"message": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )

        label = await LabelRepository.get_by_id(
            label_id=serializer.validated_data["label_id"]
        )
        if not label:
            return Response(
                {"message": "Label not found."}, status=status.HTTP_404_NOT_FOUND
            )

        if ticket.project_id != label.project_id:
            return Response(
                {"message": "Cannot attach a label from a different project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        await LabelRepository.attach_label(ticket=ticket, label=label)

        await LabelEventDispatcher.dispatch_label_event(
            ticket=ticket,
            label=label,
            actor=request.user,
            event_type=EventType.LABEL_ADDED,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TicketDetachLabelView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanManageProjectTickets]

    @extend_schema(responses={204: None})
    async def delete(self, request, ticket_id, label_id, format=None):
        """Remove a label from a ticket."""
        ticket = await TicketRepository.get_by_id(ticket_id=ticket_id, simple=False)
        if not ticket:
            return Response(
                {"message": "Ticket not found."}, status=status.HTTP_404_NOT_FOUND
            )

        label = await LabelRepository.get_by_id(label_id=label_id)
        if not label:
            return Response(
                {"message": "Label not found."}, status=status.HTTP_404_NOT_FOUND
            )

        await LabelRepository.detach_label(ticket=ticket, label=label)

        await LabelEventDispatcher.dispatch_label_event(
            ticket=ticket,
            label=label,
            actor=request.user,
            event_type=EventType.LABEL_REMOVED,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
