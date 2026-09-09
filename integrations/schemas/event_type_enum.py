from enum import StrEnum


class EventType(StrEnum):
    # --- Sprint Events ---
    SPRINT_CREATED = "sprint.created"
    SPRINT_DELETED = "sprint.deleted"
    SPRINT_STARTED = "sprint.started"
    SPRINT_COMPLETED = "sprint.completed"

    # --- Ticket Events ---
    TICKET_CREATED = "ticket.created"
    TICKET_STATUS_CHANGED = "ticket.status_changed"
    TICKET_COMPLETED = "ticket.completed"
    TICKET_MOVED_TO_BACKLOG = "ticket.moved_to_backlog"
    TICKET_ADDED_TO_SPRINT = "ticket.added_to_sprint"
    TICKET_DELETED = "ticket.deleted"
    TICKET_ASSIGNED = "ticket.assigned"
    TICKET_UNASSIGNED = "ticket.unassigned"
    TICKET_UPDATED = "ticket.updated"
    TICKET_BULK_UPDATED = "ticket.bulk_updated"

    # --- Comment Events ---
    COMMENT_CREATED = "comment.created"
    COMMENT_MENTIONED = "comment.mentioned"

    # --- Label Events ---
    LABEL_ADDED = "label.added"
    LABEL_REMOVED = "label.removed"

    # --- Team Events ---
    TEAM_MEMBER_ADDED = "team.member_added"

    # --- Project Events ---
    PROJECT_MEMBER_ADDED = "project.member_added"
