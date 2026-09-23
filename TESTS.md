# Issue Tracker — Test Coverage

**114 tests · 0 failures · all async (pytest-asyncio)**

---

## Running the Tests

**All tests:**
```bash
python -m pytest teams/ users/ comments/ projects/ tickets/ labels/ sprints/ -q
```

**Single app:**
```bash
python -m pytest teams/ -q
python -m pytest projects/ -q
python -m pytest tickets/ -q
python -m pytest labels/ -q
python -m pytest sprints/ -q
python -m pytest comments/ -q
python -m pytest users/ -q
```

**Single class:**
```bash
python -m pytest teams/tests.py::TestTeamDetail -q
```

**Single test:**
```bash
python -m pytest teams/tests.py::TestTeamDetail::test_update_team -q
```

**With full traceback on failure:**
```bash
python -m pytest teams/ users/ comments/ projects/ tickets/ labels/ sprints/ -q --tb=short
```

**Stop on first failure:**
```bash
python -m pytest teams/ users/ comments/ projects/ tickets/ labels/ sprints/ -q -x
```

> All commands assume the virtualenv is active. On Windows run `python` directly or prefix with `.venv\Scripts\python -m pytest ...`.

---

## Teams

### `TestTeamsList`
| Test | Expected |
|------|----------|
| `test_list_teams_authenticated` | 200 — returns paginated list with at least one team |
| `test_list_teams_unauthenticated` | 403 |
| `test_list_teams_empty` | 200 — empty list when user has no teams |
| `test_list_teams_pagination` | 200 — respects `limit` and `offset` |
| `test_list_teams_invalid_limit` | 400 — `limit=0` is rejected |
| `test_list_teams_limit_exceeds_max` | 400 — `limit=999` is rejected |

### `TestTeamCreate`
| Test | Expected |
|------|----------|
| `test_create_team` | 201 — team created with correct name |
| `test_create_team_missing_name` | 400 — empty body |
| `test_create_team_blank_name` | 400 — `name: ""` |
| `test_create_team_unauthenticated` | 403 |
| `test_create_team_returns_id_and_name` | 201 — response contains `id` and `name` |

### `TestTeamDetail`
| Test | Expected |
|------|----------|
| `test_get_team` | 200 — returns correct name |
| `test_get_team_not_found` | 403 — permission check on unknown UUID |
| `test_get_team_no_membership` | 403 — user is not a member of that team |
| `test_get_team_unauthenticated` | 403 |
| `test_update_team` | 200 — OWNER can rename team |
| `test_update_team_forbidden_for_member` | 403 — MEMBER role cannot update |
| `test_update_team_blank_name` | 400 — blank name rejected on update |

### `TestTeamMembers`
| Test | Expected |
|------|----------|
| `test_list_members` | 200 — total=1 after one membership |
| `test_list_members_team_not_found` | 403 — unknown team UUID |
| `test_list_members_unauthenticated` | 403 |
| `test_list_members_pagination` | 200 — `limit=2` returns 2 of 4 members |
| `test_list_members_offset` | 200 — `offset=2` skips first two |
| `test_list_members_no_permission` | 403 — user not a member of that team |

---

## Users

### `TestUsersList`
| Test | Expected |
|------|----------|
| `test_list_users_superadmin` | 200 — super admin can list all users |
| `test_list_users_forbidden_for_standard` | 403 — standard user is denied |
| `test_list_users_unauthenticated` | 403 |
| `test_list_users_pagination` | 200 — `limit=1` returns at most 1 item |

### `TestUserDetail`
| Test | Expected |
|------|----------|
| `test_get_own_profile` | 200 — ID in response matches authenticated user |
| `test_get_other_user` | 200 — any authenticated user can fetch any profile |
| `test_get_user_not_found` | 404 |

---

## Projects

### `TestProjectsList`
| Test | Expected |
|------|----------|
| `test_list_projects_authenticated` | 200 — returns projects the user belongs to |
| `test_list_projects_empty` | 200 — empty list when no projects |
| `test_list_projects_unauthenticated` | 403 |
| `test_list_projects_pagination` | 200 — `limit=2` returns at most 2 items |

### `TestProjectCreate`
| Test | Expected |
|------|----------|
| `test_create_project` | 201 — OWNER creates project in their team |
| `test_create_project_missing_fields` | 400 — empty body |
| `test_create_project_unauthenticated` | 403 |
| `test_create_project_team_not_found` | 403 — permission check fails on unknown team UUID |

### `TestProjectDetail`
| Test | Expected |
|------|----------|
| `test_get_project` | 200 — returns correct project name |
| `test_get_project_not_found` | 403 — permission check on unknown UUID |
| `test_get_project_unauthenticated` | 403 |
| `test_update_project` | 200 — OWNER can rename project |

### `TestProjectMembers`
| Test | Expected |
|------|----------|
| `test_list_project_members` | 200 — total=1 after project creation (creator is OWNER) |
| `test_list_project_members_unauthenticated` | 403 |
| `test_list_projects_in_team` | 200 — lists projects scoped to a team |
| `test_list_projects_in_team_empty` | 200 — empty list when team has no projects |

### `TestProjectInvalidPagination`
| Test | Expected |
|------|----------|
| `test_list_projects_invalid_limit` | 400 — `limit=0` |
| `test_list_projects_limit_exceeds_max` | 400 — `limit=999` |

---

## Tickets

### `TestTicketList`
| Test | Expected |
|------|----------|
| `test_list_tickets` | 200 — returns ticket with correct title |
| `test_list_tickets_empty` | 200 — total=0 |
| `test_list_tickets_pagination` | 200 — `limit=2` of 5 tickets |
| `test_list_tickets_project_not_found` | 403 — permission check on unknown project |
| `test_list_tickets_unauthenticated` | 403 |

### `TestTicketCreate`
| Test | Expected |
|------|----------|
| `test_create_ticket` | 201 — ticket created with correct title |
| `test_create_ticket_missing_title` | 400 |
| `test_create_ticket_invalid_type` | 400 — `type: "invalid_type"` |

### `TestTicketDetail`
| Test | Expected |
|------|----------|
| `test_get_ticket` | 200 — returns ticket by ID |
| `test_get_ticket_not_found` | 404 — unknown ticket UUID |
| `test_get_ticket_unauthenticated` | 403 |
| `test_update_ticket` | 200 — title updated |
| `test_delete_ticket` | 204 — soft delete succeeds |

### `TestProjectBoard`
| Test | Expected |
|------|----------|
| `test_list_backlog` | 200 — tickets not assigned to a sprint appear in backlog |
| `test_list_board` | 200 — empty when no active sprint |
| `test_list_backlog_unauthenticated` | 403 |
| `test_list_tickets_filter_by_type` | 200 — `?type=bug` returns only bugs |
| `test_list_tickets_filter_by_status` | 200 — `?status=in_progress` returns only in-progress |

### `TestTicketChildren`
| Test | Expected |
|------|----------|
| `test_list_children` | 200 — subtask appears under parent ticket |

---

## Labels

### `TestLabelsList`
| Test | Expected |
|------|----------|
| `test_list_labels` | 200 — returns label with correct name |
| `test_list_labels_empty` | 200 — total=0 |
| `test_list_labels_project_not_found` | 403 — permission check on unknown project |
| `test_list_labels_unauthenticated` | 403 |
| `test_list_labels_pagination` | 200 — `limit=2` of 4 labels |

### `TestLabelCreate`
| Test | Expected |
|------|----------|
| `test_create_label` | 201 — label created with correct name |
| `test_create_label_missing_fields` | 400 — empty body |
| `test_create_label_duplicate_name` | 400 — same name in same project |
| `test_create_label_unauthenticated` | 403 |

### `TestLabelUpdate`
| Test | Expected |
|------|----------|
| `test_update_label` | 200 — name and color updated |
| `test_update_label_unauthenticated` | 403 |
| `test_delete_label` | 200 — label deleted successfully |
| `test_delete_label_unauthenticated` | 403 |

---

## Sprints

### `TestSprintsList`
| Test | Expected |
|------|----------|
| `test_list_sprints` | 200 — total=1 after one sprint |
| `test_list_sprints_filter_by_status` | 200 — `?status=active` returns only active sprints |
| `test_list_sprints_invalid_status` | 400 — `?status=invalid` |
| `test_list_sprints_unauthenticated` | 403 |
| `test_list_sprints_empty` | 200 — total=0 |
| `test_list_sprints_project_not_found` | 403 — permission check on unknown project |

### `TestSprintCreate`
| Test | Expected |
|------|----------|
| `test_create_sprint` | 201 — response contains `sprint_id` |
| `test_create_sprint_missing_name` | 400 — empty body |
| `test_create_sprint_unauthenticated` | 403 |

### `TestSprintDetail`
| Test | Expected |
|------|----------|
| `test_get_sprint` | 200 — returns sprint with correct name |
| `test_get_sprint_not_found` | 404 — unknown sprint UUID |
| `test_update_sprint` | 200 — name updated |
| `test_update_sprint_unauthenticated` | 403 |

### `TestSprintLifecycle`
| Test | Expected |
|------|----------|
| `test_start_sprint` | 200 — PLANNED → ACTIVE |
| `test_start_already_active_sprint` | 400 — cannot start an already-active sprint |
| `test_complete_sprint` | 200 — ACTIVE → COMPLETED; response includes `rolled_over_tickets_count` |
| `test_complete_planned_sprint` | 400 — cannot complete a PLANNED sprint |

---

## Comments

### `TestCommentsList`
| Test | Expected |
|------|----------|
| `test_list_comments` | 200 — total=1, correct content |
| `test_list_comments_empty` | 200 — total=0 |
| `test_list_comments_ticket_not_found` | 404 — unknown ticket UUID (unauthenticated path) |
| `test_list_comments_pagination` | 200 — `limit=2` of 5 comments |
| `test_list_comments_unauthenticated` | 403 |
| `test_list_comments_ticket_not_found_authenticated` | 404 — authenticated request for missing ticket |

### `TestCommentCreate`
| Test | Expected |
|------|----------|
| `test_create_comment` | 201 — comment created with correct content |
| `test_create_comment_empty_content` | 400 — blank content rejected |
| `test_create_comment_unauthenticated` | 403 |
| `test_create_comment_ticket_not_found` | 404 |

### `TestCommentUpdate`
| Test | Expected |
|------|----------|
| `test_update_comment` | 200 — author can edit their own comment |
| `test_update_comment_other_user` | 403 — non-author without moderation rights cannot edit |
| `test_update_comment_not_found` | 404 |

### `TestCommentDelete`
| Test | Expected |
|------|----------|
| `test_delete_comment` | 204 — author can soft-delete their own comment |
| `test_delete_comment_other_user` | 403 — non-author without moderation rights cannot delete |
| `test_delete_comment_not_found` | 404 |

---

## Notes

- All tests use Django `AsyncClient` with the `headers=` API (required for ASGI mode).
- All unauthenticated requests return **403** because `JWTAuthentication` does not implement `authenticate_header()`, causing DRF to convert `NotAuthenticated` → 403 instead of 401.
- Permission checks run before the view handler, so requests to resources the user cannot access (unknown UUIDs, no membership) return **403** rather than 404.
- A production bug was discovered and fixed during testing: `LabelRepository.create` was returning a label without `select_related("project")`, causing a `SynchronousOnlyOperation` 500 on every label creation.
