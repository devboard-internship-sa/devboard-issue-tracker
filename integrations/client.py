import uuid
from typing import Any, Dict, List, Optional

from rest_framework import status

from devboard_issue_tracker.config import settings
from integrations.schemas import (
    IntegrationEventEnvelope,
)
from shared.services.logging import logger
from shared.services.service_retry import call_service_with_retry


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
        """Serializes and sends an event using exponential backoff retry."""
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

        res_data, res_status = await call_service_with_retry(
            base_url=settings.DEVBOARD_INTEGRATIONS_URL,
            endpoint="/api/events",
            method="POST",
            data=event.model_dump(mode="json"),
            max_retries=3,
            base_delay=0.5,
        )

        if res_status not in (
            status.HTTP_200_OK,
            status.HTTP_201_CREATED,
            status.HTTP_202_ACCEPTED,
            status.HTTP_204_NO_CONTENT,
        ):
            logger.error(
                "Event '%s' permanently failed dispatch with status %s: %s",
                event_type,
                res_status,
                res_data,
            )
            return False

        return True
