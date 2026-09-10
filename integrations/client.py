import uuid
from typing import Any, Dict, List, Optional

from rest_framework import status

from devboard_issue_tracker.config import settings
from integrations.schemas import (
    IntegrationEventEnvelope,
)
from shared.services.logging import logger
from shared.services.service_client import ServiceClient


class IntegrationClient:
    @staticmethod
    async def push_event(
        event_type: str,
        payload: Dict[str, Any],
        team_id: Optional[uuid.UUID | str] = None,
        project_id: Optional[uuid.UUID | str] = None,
        user_id: Optional[uuid.UUID | str] = None,
        recipient_ids: Optional[List[uuid.UUID | str]] = None,
        source: str = "core",
    ) -> bool:
        """Serializes and sends an event to the /api/events endpoint."""
        try:
            event = IntegrationEventEnvelope(
                event_type=event_type,
                team_id=team_id,
                project_id=project_id,
                user_id=user_id,
                recipient_ids=recipient_ids or [],
                source=source,
                payload=payload,
            )
        except Exception as err:
            logger.warning("Invalid integration event envelope: %s", err)
            return False

        internal_headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

        try:
            res_data, res_status = await ServiceClient.post(
                settings.DEVBOARD_INTEGRATIONS_URL,
                "/api/events",
                data=event.model_dump(mode="json"),
                headers=internal_headers,
            )

            if res_status not in (
                status.HTTP_200_OK,
                status.HTTP_201_CREATED,
                status.HTTP_202_ACCEPTED,
                status.HTTP_204_NO_CONTENT,
            ):
                logger.warning(
                    "Integrations service returned non-success status %s for event '%s': %s",
                    res_status,
                    event_type,
                    res_data,
                )
                return False

            return True

        except Exception as e:
            logger.error(
                "Failed to send event '%s' to integrations service: %s",
                event_type,
                str(e),
            )
            return False
