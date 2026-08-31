from projects.models import ProjectRole
from teams.models import TeamRole


class Perm:
    # --- Team actions ---
    TEAM_VIEW = "team:view"
    TEAM_EDIT = "team:edit"
    TEAM_DELETE = "team:delete"
    TEAM_MANAGE_MEMBERS = "team:manage_members"
    TEAM_TRANSFER_OWNERSHIP = "team:transfer_ownership"
    PROJECT_CREATE = "project:create"

    # --- Project actions ---
    PROJECT_VIEW = "project:view"
    PROJECT_EDIT = "project:edit"
    PROJECT_DELETE = "project:delete"
    PROJECT_MANAGE_MEMBERS = "project:manage_members"
    PROJECT_TRANSFER_OWNERSHIP = "project:transfer_ownership"

    # --- Work Entity Actions ---
    SPRINT_MANAGE = "sprint:manage"
    TICKET_MANAGE = "ticket:manage"

    # --- Label Actions ---
    LABEL_MANAGE = "label:manage"

    # --- Comment Actions ---
    COMMENT_CREATE = "comment:create"
    COMMENT_MODERATE = "comment:moderate"


TEAM_ROLE_PERMISSIONS = {
    TeamRole.OWNER: {
        Perm.TEAM_VIEW,
        Perm.TEAM_EDIT,
        Perm.TEAM_DELETE,
        Perm.TEAM_MANAGE_MEMBERS,
        Perm.TEAM_TRANSFER_OWNERSHIP,
        Perm.PROJECT_CREATE,
    },
    TeamRole.ADMIN: {
        Perm.TEAM_VIEW,
        Perm.TEAM_EDIT,
        Perm.TEAM_MANAGE_MEMBERS,
        Perm.PROJECT_CREATE,
    },
    TeamRole.MEMBER: {
        Perm.TEAM_VIEW,
    },
}


PROJECT_ROLE_PERMISSIONS = {
    ProjectRole.OWNER: {
        Perm.PROJECT_VIEW,
        Perm.PROJECT_EDIT,
        Perm.PROJECT_DELETE,
        Perm.PROJECT_MANAGE_MEMBERS,
        Perm.PROJECT_TRANSFER_OWNERSHIP,
        Perm.SPRINT_MANAGE,
        Perm.LABEL_MANAGE,
        Perm.TICKET_MANAGE,
        Perm.COMMENT_CREATE,
        Perm.COMMENT_MODERATE,
    },
    ProjectRole.PROJECT_ADMIN: {
        Perm.PROJECT_VIEW,
        Perm.PROJECT_EDIT,
        Perm.PROJECT_MANAGE_MEMBERS,
        Perm.SPRINT_MANAGE,
        Perm.LABEL_MANAGE,
        Perm.TICKET_MANAGE,
        Perm.COMMENT_CREATE,
        Perm.COMMENT_MODERATE,
    },
    ProjectRole.CONTRIBUTOR: {
        Perm.PROJECT_VIEW,
        Perm.LABEL_MANAGE,
        Perm.TICKET_MANAGE,
        Perm.COMMENT_CREATE,
    },
    ProjectRole.VIEWER: {
        Perm.PROJECT_VIEW,
        Perm.COMMENT_CREATE,
    },
}
