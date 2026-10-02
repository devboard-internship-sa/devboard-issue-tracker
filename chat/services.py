import uuid
from typing import Any, Dict, Tuple

from rest_framework.exceptions import NotFound

from devboard_issue_tracker.config import settings
from shared.repositories.project_repository import ProjectRepository
from shared.services.service_client import ServiceClient


class ChatService:
    @staticmethod
    async def _verify_project(project_id: uuid.UUID):
        project = await ProjectRepository.get_by_id(project_id=project_id)
        if not project:
            raise NotFound("Project not found.")
        return project

    @classmethod
    async def chat(
        cls,
        project_id: uuid.UUID,
        message: str,
        jwt_token: str,
        user_id: str,
    ) -> Tuple[Dict[str, Any], int]:
        """Forward a chat message to the chat service and return the reply."""
        await cls._verify_project(project_id)

        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
            "Authorization": f"Bearer {jwt_token}",
            "X-User-Id": user_id,
        }

        response_data, status_code = await ServiceClient.post(
            settings.DEVBOARD_CHAT_URL,
            f"/api/chat/projects/{project_id}/",
            data={"message": message},
            headers=headers,
            timeout=60.0,
        )

        return response_data, status_code
