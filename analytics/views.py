import uuid

from asgiref.sync import sync_to_async
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analytics.serializers import (
    ActivityPaginationQuerySerializer,
    BurndownReportQuerySerializer,
    BurndownReportResponseSerializer,
    ChatRequestSerializer,
    ChatResponseSerializer,
    DailyProjectSummaryItemSerializer,
    PaginatedActivityFeedResponseSerializer,
    PaginatedTicketActivityResponseSerializer,
    PaginatedVelocityReportSerializer,
    SprintVelocityRequestSerializer,
    UserActivityQuerySerializer,
    UserActivityReportResponseSerializer,
)
from analytics.services import AnalyticsService
from shared.async_views import AsyncAPIView
from shared.permissions.project_permissions import CanViewProject
from shared.repositories.project_repository import ProjectRepository
from shared.services.internal_service import IsInternalService


class SprintVelocityReportProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[SprintVelocityRequestSerializer],
        responses={200: PaginatedVelocityReportSerializer},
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
            project_id=project_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)


class ProjectSummaryProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        responses={200: DailyProjectSummaryItemSerializer(many=True)},
    )
    async def get(self, request, project_id: uuid.UUID):
        """
        Returns the current ticket count by status and recent points completed for
        the project for the last 7 days.
        """
        response_data, status_code = await AnalyticsService.get_project_summary(
            project_id=project_id,
        )

        return Response(data=response_data, status=status_code)


class ProjectActivityReportProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[UserActivityQuerySerializer],
        responses={200: UserActivityReportResponseSerializer},
    )
    async def get(self, request, project_id: uuid.UUID):
        """
        Fetches user activity totals over a date range with optional daily trend charts.
        If user_id is omited it returns the users activity for the project. If date range
        is omited, it fetches the last 30 days.
        """
        serializer = UserActivityQuerySerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await AnalyticsService.get_project_activity_report(
            project_id=project_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)


class ProjectBurndownReportProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[BurndownReportQuerySerializer],
        responses={200: BurndownReportResponseSerializer},
    )
    async def get(self, request, project_id: uuid.UUID):
        """
        Computes daily burndown time-series including actual remaining points and linear
        ideal burndown slope for a specific sprint.
        """
        serializer = BurndownReportQuerySerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await AnalyticsService.get_sprint_burndown_report(
            project_id=project_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)


class ProjectActivityFeedProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[ActivityPaginationQuerySerializer],
        responses={200: PaginatedActivityFeedResponseSerializer},
    )
    async def get(self, request, project_id: uuid.UUID):
        """
        Retrieves a paginated human-readable activity feed for a specific project
        sorted most recent first.
        """
        serializer = ActivityPaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await AnalyticsService.get_project_activity_feed(
            project_id=project_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)


class TicketActivityFeedProxyView(AsyncAPIView):
    permission_classes = [IsAuthenticated, CanViewProject]

    @extend_schema(
        parameters=[ActivityPaginationQuerySerializer],
        responses={200: PaginatedTicketActivityResponseSerializer},
    )
    async def get(self, request, ticket_id: uuid.UUID):
        """
        Returns ticket events from Mongo and external git activities from Postgres sorted
        newest first.
        """
        serializer = ActivityPaginationQuerySerializer(data=request.query_params)
        if not await sync_to_async(serializer.is_valid)():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        response_data, status_code = await AnalyticsService.get_ticket_activity_feed(
            ticket_id=ticket_id,
            query_params=serializer.validated_data,
        )

        return Response(data=response_data, status=status_code)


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

        response_data, status_code = await AnalyticsService.chat(
            project_id=project_id,
            message=serializer.validated_data["message"],
        )
        return Response(data=response_data, status=status_code)


class ProjectMembersInternalView(AsyncAPIView):
    permission_classes = [IsInternalService]

    async def get(self, request, project_id, format=None):
        """Returns all project members with names. For internal service calls only."""
        _, memberships, _ = await ProjectRepository.get_project_members_paginated(
            project_id, limit=200, offset=0
        )
        data = [
            {
                "id": str(m.user.id),
                "name": f"{m.user.first_name} {m.user.last_name}",
            }
            for m in memberships
        ]
        return Response(data, status=200)
