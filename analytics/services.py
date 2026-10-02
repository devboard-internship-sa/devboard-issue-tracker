import uuid
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from rest_framework.exceptions import NotFound

from devboard_issue_tracker.config import settings
from shared.repositories.project_repository import ProjectRepository
from shared.repositories.sprint_repository import SprintRepository
from shared.repositories.ticket_repository import TicketRepository
from shared.repositories.user_repository import UserRepository
from shared.services.service_client import ServiceClient


class AnalyticsService:
    @staticmethod
    async def _verify_project(project_id: uuid.UUID):
        """Ensure project exists or raise a 404."""
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")
        return project

    @staticmethod
    async def _verify_sprint(sprint_id: uuid.UUID, project_id: uuid.UUID):
        """Ensure sprint exists and belongs to the given project."""
        sprint = await SprintRepository.get_by_id(sprint_id)
        if not sprint or sprint.project_id != project_id:
            raise NotFound("Sprint not found.")
        return sprint

    @staticmethod
    async def _verify_user(user_id: uuid.UUID):
        """Ensure user exists or raise a 404."""
        user = await UserRepository.get_by_id(user_id)
        if not user:
            raise NotFound("User not found.")
        return user

    @staticmethod
    async def _verify_ticket(ticket_id: uuid.UUID):
        """Ensure ticket exists or raise a 404."""
        ticket = await TicketRepository.get_by_id(ticket_id)
        if not ticket:
            raise NotFound("Ticket not found.")
        return ticket

    @staticmethod
    def _format_params(params: Dict[str, Any]) -> Dict[str, Any]:
        """Convert UUIDs and dates to strings, discarding None values."""
        formatted = {}
        for key, value in params.items():
            if value is None:
                continue
            if isinstance(value, uuid.UUID):
                formatted[key] = str(value)
            elif isinstance(value, date):
                formatted[key] = value.isoformat()
            else:
                formatted[key] = value
        return formatted

    @classmethod
    async def _proxy_get(
        cls,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, int]:
        """Centralized authenticated GET forwarder to Analytics service."""
        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }
        clean_params = cls._format_params(params) if params else None

        response_data, status_code, _ = await ServiceClient.get(
            settings.DEVBOARD_ANALYTICS_URL,
            endpoint,
            params=clean_params,
            headers=internal_headers,
        )
        return response_data, status_code

    @classmethod
    async def get_velocity_report(
        cls,
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Fetch velocity report for a sprint or historical series."""
        await cls._verify_project(project_id)

        sprint_id = query_params.get("sprint_id")
        if sprint_id is not None:
            await cls._verify_sprint(sprint_id=sprint_id, project_id=project_id)

        return await cls._proxy_get(
            "/api/reports/velocity/",
            params={"project_id": project_id, **query_params},
        )

    @classmethod
    async def get_project_summary(
        cls,
        project_id: uuid.UUID,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Fetch current ticket count by status and recent points completed."""
        await cls._verify_project(project_id)

        return await cls._proxy_get(
            "/api/reports/project-summary/",
            params={"project_id": project_id},
        )

    @classmethod
    async def get_project_activity_report(
        cls,
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], int]:
        """Fetch user activity totals and trend lines over a date range."""
        await cls._verify_project(project_id)

        user_id = query_params.get("user_id")
        if user_id is not None:
            await cls._verify_user(user_id=user_id)

        return await cls._proxy_get(
            "/api/reports/activity/",
            params={"project_id": project_id, **query_params},
        )

    @classmethod
    async def get_sprint_burndown_report(
        cls,
        project_id: uuid.UUID,
        query_params: Dict[str, Any],
    ) -> Tuple[Dict[str, Any], int]:
        """Fetch daily actual and ideal burndown slope for a sprint."""
        await cls._verify_project(project_id)

        sprint_id = query_params.get("sprint_id")
        if sprint_id is not None:
            await cls._verify_sprint(sprint_id=sprint_id, project_id=project_id)

        return await cls._proxy_get(
            "/api/reports/burndown/",
            params={"project_id": project_id, **query_params},
        )

    @classmethod
    async def get_project_activity_feed(
        cls,
        project_id: uuid.UUID,
        query_params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Dict[str, Any], int]:
        """Verify project existence and proxy paginated project activity from Analytics."""
        await cls._verify_project(project_id)

        return await cls._proxy_get(
            f"/api/activity/projects/{project_id}/",
            params=query_params,
        )

    @classmethod
    async def get_ticket_activity_feed(
        cls,
        ticket_id: uuid.UUID,
        query_params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Dict[str, Any], int]:
        """Verify ticket existence and proxy full merged ticket history from Analytics."""
        await cls._verify_ticket(ticket_id)

        return await cls._proxy_get(
            f"/api/activity/tickets/{ticket_id}/",
            params=query_params,
        )

<<<<<<< Updated upstream
    @classmethod
    async def chat(
        cls, project_id: uuid.UUID, message: str
    ) -> Tuple[Dict[str, Any], int]:
        """Forward a chat message to the analytics service and return the reply."""
        await cls._verify_project(project_id)

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_ANALYTICS_URL,
            f"/api/chat/projects/{project_id}/",
            data={"message": message},
            headers=internal_headers,
            timeout=60.0,
        )

        return response_data, status_code
=======
>>>>>>> Stashed changes
