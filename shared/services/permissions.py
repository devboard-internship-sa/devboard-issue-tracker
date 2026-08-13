from rest_framework.permissions import BasePermission

from devboard_issue_tracker.config import settings


class IsInternalService(BasePermission):
    """Allows access only to requests containing a valid internal service key header."""

    async def has_permission(self, request, view):
        service_key = request.headers.get("X-Internal-Service-Key")
        if not service_key:
            return False

        return service_key == settings.INTERNAL_SERVICE_SECRET.get_secret_value()
