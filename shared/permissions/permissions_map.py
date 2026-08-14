class Perm:
    TEAM_VIEW = "team:view"
    TEAM_EDIT = "team:edit"
    TEAM_DELETE = "team:delete"
    TEAM_MANAGE_MEMBERS = "team:manage_members"
    TEAM_TRANSFER_OWNERSHIP = "team:transfer_ownership"


TEAM_ROLE_PERMISSIONS = {
    "owner": {
        Perm.TEAM_VIEW,
        Perm.TEAM_EDIT,
        Perm.TEAM_DELETE,
        Perm.TEAM_MANAGE_MEMBERS,
        Perm.TEAM_TRANSFER_OWNERSHIP,
    },
    "admin": {
        Perm.TEAM_VIEW,
        Perm.TEAM_EDIT,
        Perm.TEAM_MANAGE_MEMBERS,
    },
    "member": {
        Perm.TEAM_VIEW,
    },
}
