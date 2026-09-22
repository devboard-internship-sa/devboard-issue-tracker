import uuid

from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analytics.serializers import (
    SprintVelocityItemSerializer,
    SprintVelocityRequestSerializer,
)
from analytics.services import AnalyticsService
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import CanViewProject


class SprintVelocityReportProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[SprintVelocityRequestSerializer],
        responses={200: SprintVelocityItemSerializer(many=True)},
    )
    async def get(self, request, project_id: uuid.UUID):
        """
        Returns completed story points per sprint for velocity tracking. Fetches
        a single sprint (computed live if active) or a series of completed sprints.
        """
        serializer = SprintVelocityRequestSerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await AnalyticsService.get_velocity_report(
            user=request.user,
            project_id=project_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)
