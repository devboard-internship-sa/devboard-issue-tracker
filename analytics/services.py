import uuid
from typing import Any, Dict, List, Tuple

from rest_framework.exceptions import NotFound

from devboard_issue_tracker.config import settings
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient


class AnalyticsService:
    @staticmethod
    async def get_velocity_report(
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Verify project and sprint existence, then calls analytics service for
        the velocity report."""
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")

        sprint_id = query_params.get("sprint_id")
        if sprint_id is not None:
            sprint = await SprintRepository.get_by_id(sprint_id)
            if not sprint or sprint.project_id != project.id:
                raise NotFound("Sprint not found.")

        outbound_params = {
            "project_id": str(project_id),
            **{
                k: str(v) if isinstance(v, uuid.UUID) else v
                for k, v in query_params.items()
                if v is not None
            },
        }

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_ANALYTICS_URL,
            "/api/reports/velocity/",
            params=outbound_params,
            headers=internal_headers,
        )

        return response_data, status_code

    @staticmethod
    async def get_project_summary(
        project_id: uuid.UUID,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Verify project existence, then calls analytics service for the project summary"""
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        response_data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_ANALYTICS_URL,
            "/api/reports/project-summary/",
            params={"project_id": str(project_id)},
            headers=internal_headers,
        )

        return response_data, status_code

    @staticmethod
    async def get_project_activity_report(
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Verify project and user existence, then calls analytics service for
        the project activity report."""
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")

        user_id = query_params.get("user_id")
        if user_id is not None:
            user = await UserRepository.get_by_id(user_id)
            if not user:
                raise NotFound("User not found.")

        outbound_params = {
            "project_id": str(project_id),
            **{
                k: str(v) if isinstance(v, uuid.UUID) else v
                for k, v in query_params.items()
                if v is not None
            },
        }

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_ANALYTICS_URL,
            "/api/reports/activity/",
            params=outbound_params,
            headers=internal_headers,
        )

        return response_data, status_code

    @staticmethod
    async def get_sprint_burndown_report(
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], int]:
        """Verify project and sprint existence, then calls analytics service for
        the sprint burndown report."""
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")

        sprint_id = query_params.get("sprint_id")
        if sprint_id is not None:
            sprint = await SprintRepository.get_by_id(sprint_id)
            if not sprint or sprint.project_id != project.id:
                raise NotFound("Sprint not found.")

        outbound_params = {
            "project_id": str(project_id),
            **{
                k: str(v) if isinstance(v, uuid.UUID) else v
                for k, v in query_params.items()
                if v is not None
            },
        }

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        response_data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_ANALYTICS_URL,
            "/api/reports/burndown/",
            params=outbound_params,
            headers=internal_headers,
        )

        return response_data, status_code
