import asyncio
from typing import Any, Callable, List, Tuple

from shared.services.logging import logger


async def execute_soft_delete_with_retry(
    delete_coroutine_fn: Callable[..., Any],
    *args,
    entity_type: str,
    entity_id: Any,
    max_attempts: int = 3,
    base_delay: float = 0.2,
    **kwargs,
) -> Tuple[bool, List[Any]]:
    """
    Executes a repository soft-delete method with exponential backoff retries.
    Used as a reconciliation path when external cleanups have already succeeded.
    Returns (deleted: bool, file_ids: list).
    """
    deleted = False
    file_ids = []

    for attempt in range(1, max_attempts + 1):
        try:
            deleted, file_ids = await delete_coroutine_fn(*args, **kwargs)
            if deleted:
                return True, file_ids
        except Exception as exc:
            logger.warning(
                "Attempt %d/%d: Exception during %s soft-delete (%s): %s",
                attempt,
                max_attempts,
                entity_type,
                entity_id,
                exc,
            )

        if attempt < max_attempts:
            await asyncio.sleep(base_delay * (2 ** (attempt - 1)))

    logger.warning(
        "RECONCILIATION FAILURE: External cleanup succeeded, but "
        "local %s soft-delete (%s) persistently failed after %d attempts.",
        entity_type,
        entity_id,
        max_attempts,
    )
    return False, []
