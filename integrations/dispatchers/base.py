import string
from typing import Any, Optional

from shared.repositories.ticket_repository import TicketRepository
from tickets.models import Ticket
from users.models import User


class BaseEventDispatcher:
    @staticmethod
    def get_user_display_name(user: User, formatted: bool = False) -> str:
        """Extracts user display name with fallback to username."""
        raw_name = f"{user.first_name} {user.last_name}".strip() or user.username
        return string.capwords(raw_name) if formatted else raw_name

    @staticmethod
    async def resolve_ticket_key(ticket: Ticket) -> str:
        """Safely resolves formatted ticket key with fallback."""
        key = await TicketRepository.get_ticket_key(ticket.id)
        if key:
            return key
        project_key = getattr(getattr(ticket, "project", None), "key", "Ticket")
        return f"{project_key}-{ticket.number}"

    @staticmethod
    def get_project_name(entity: Any) -> Optional[str]:
        """Safely resolves project name from a ticket or sprint instance."""
        project = getattr(entity, "project", None)
        return getattr(project, "name", None)
