import logging

from asgiref.sync import sync_to_async
from django.db import IntegrityError
from rest_framework import status
from rest_framework.response import Response

from devboard_issue_tracker.config import settings
from shared.services.service_client import ServiceClient
from users.serializers import UserCreateSerializer

logger = logging.getLogger(__name__)


async def create_local_user_with_rollback(
    user_id: str, local_user_data: dict
) -> tuple[bool, Response]:
    """
    Attempts to create the local profile.
    If creation fails, executes and verifies rollback against the Auth service.
    """
    create_serializer = UserCreateSerializer(data=local_user_data)
    local_creation_success = False
    error_response = {}

    if await sync_to_async(create_serializer.is_valid)():
        try:
            await sync_to_async(create_serializer.save)()
            local_creation_success = True
        except IntegrityError:
            error_response = {"message": "Failed due to a database conflict."}
        except Exception as e:
            error_response = {"message": f"Database creation failed: {str(e)}"}
    else:
        error_response = create_serializer.errors

    if local_creation_success:
        return True, Response(create_serializer.data, status=status.HTTP_201_CREATED)

    # ROLLBACK
    logger.warning(
        f"Local user creation failed for auth user {user_id}. Initiating rollback..."
    )

    internal_headers = {
        "X-Internal-Service-Key": settings.INTERNAL_SERVICE_SECRET.get_secret_value(),
    }

    rollback_data, rollback_status = await ServiceClient.delete(
        settings.DEVBOARD_AUTH_URL,
        f"/api/auth/internal/rollback/{user_id}",
        headers=internal_headers,
    )

    # Verify rollback outcome
    if rollback_status not in [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT]:
        logger.warning(
            f"CRITICAL: User rollback failed for user {user_id}! "
            f"Auth API returned status {rollback_status}: {rollback_data}. "
            f"System is now in an inconsistent state (Auth user exists without profile)."
        )
        return False, Response(
            {
                "message": "User profile creation failed and compensating rollback could not be completed.",
                "details": error_response,
                "rollback_error": rollback_data,
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Rollback succeeded
    return False, Response(error_response, status=status.HTTP_400_BAD_REQUEST)
