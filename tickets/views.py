from asgiref.sync import sync_to_async
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from shared.async_views import AsyncAPIView
from shared.repositories.ticket_repository import TicketRepository
from tickets.serializers import (
    TicketCreateUpdateSerializer,
    TicketDetailSerializer,
    TicketMinimalSerializer,
)
from tickets.services import TicketService


class ProjectTicketsView(AsyncAPIView):
    permission_classes = [IsAuthenticated]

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
