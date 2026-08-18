import asyncio

from devboard_issue_tracker.config import settings

from shared.services.logging import logger
from shared.services.service_client import ServiceClient


async def send_email_with_retry(
    endpoint: str,
    payload: dict,
    max_retries: int = 3,
    base_delay: float = 1.0,
) -> bool:
    """Sends email payload to the email service with exponential backoff retries."""
    headers = {
        "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
    }

    for attempt in range(1, max_retries + 1):
        try:
            data, status_code = await ServiceClient.post(
                settings.DEVBOARD_EMAIL_URL,
                endpoint,
                data=payload,
                headers=headers,
            )
            if 200 <= status_code < 300:
                logger.info(
                    f"Email notification sent successfully to {payload.get('email')}"
                )
                return True

            logger.warning(
                f"Attempt {attempt}/{max_retries}: Email service returned status {status_code}: {data}"
            )
        except Exception as exc:
            logger.warning(
                f"Attempt {attempt}/{max_retries}: Failed to reach email service: {exc}"
            )

        if attempt < max_retries:
            delay = base_delay * (2 ** (attempt - 1))  # 1s, 2s, 4s
            await asyncio.sleep(delay)

    logger.error(
        f"Failed to send email notification to {payload.get('email')} after {max_retries} attempts"
    )
    return False
