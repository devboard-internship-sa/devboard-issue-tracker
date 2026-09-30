import hmac

from rest_framework.permissions import BasePermission

from devboard_issue_tracker.config import settings


class IsInternalService(BasePermission):
    """Allows access only to internal services using the shared api key."""

    def has_permission(self, request, view):
        key = request.headers.get("X-Internal-Service-Key", "")
        expected = settings.INTERNAL_SERVICE_SECRET.get_secret_value()
        return hmac.compare_digest(key, expected)
