import uuid

from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from chat.serializers import ChatRequestSerializer, ChatResponseSerializer
from chat.services import ChatService
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import CanViewProject


class ChatProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        request=ChatRequestSerializer,
        responses={200: ChatResponseSerializer},
    )
    async def post(self, request, project_id: uuid.UUID):
        """Send a natural language question about the project and get an AI-generated answer."""
        serializer = ChatRequestSerializer(data=request.data)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await ChatService.chat(
            project_id=project_id,
            message=serializer.validated_data["message"],
            jwt_token=request.auth,
            user_id=str(request.user.id),
        )
        return Response(data=response_data, status=status_code)
