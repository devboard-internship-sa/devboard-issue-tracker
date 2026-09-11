import asyncio
from typing import Any, Dict, Optional, Tuple

from rest_framework import status

from devboard_issue_tracker.config import settings
from shared.services.logging import logger
from shared.services.service_client import ServiceClient


async def call_service_with_retry(
    base_url: str,
    endpoint: str,
    method: str = "POST",
    data: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
    max_retries: int = 3,
    base_delay: float = 1.0,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[Optional[Any], int]:
    """
    Executes an HTTP service call with exponential backoff (1s, 2s, 4s).
    Automatically injects the internal service secret header.
    Returns (response_data, status_code).
    """
    if headers is None:
        headers = {
            "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
        }

    last_status = status.HTTP_500_INTERNAL_SERVER_ERROR
    last_data = None

    for attempt in range(1, max_retries + 1):
        try:
            if method.upper() == "POST":
                last_data, last_status = await ServiceClient.post(
                    base_url, endpoint, data=data, headers=headers
                )
            elif method.upper() == "GET":
                last_data, last_status, _ = await ServiceClient.get(
                    base_url, endpoint, params=params, headers=headers
                )
            elif method.upper() == "DELETE":
                last_data, last_status = await ServiceClient.delete(
                    base_url, endpoint, headers=headers
                )

            if 200 <= last_status < 300:
                return last_data, last_status

            if 400 <= last_status < 500 and last_status != 429:
                logger.error(
                    f"Permanent client error ({last_status}) calling {base_url}{endpoint}: {last_data}"
                )
                return last_data, last_status

            logger.warning(
                f"Attempt {attempt}/{max_retries}: Service call to {base_url}{endpoint} returned {last_status}: {last_data}"
            )
        except Exception as exc:
            logger.warning(
                f"Attempt {attempt}/{max_retries}: Failed to reach {base_url}{endpoint}: {exc}"
            )
            last_data = {"error": str(exc)}
            last_status = status.HTTP_503_SERVICE_UNAVAILABLE

        if attempt < max_retries:
            delay = base_delay * (2 ** (attempt - 1))
            await asyncio.sleep(delay)

    logger.error(
        f"Failed call to {base_url}{endpoint} after {max_retries} attempts. Final status: {last_status}"
    )
    return last_data, last_status
