import asyncio
import os
import random
import sys
from pathlib import Path

import httpx

from devboard_issue_tracker.config import settings

# Add project root to sys.path so we can import config.py directly
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent.parent
sys.path.insert(0, str(project_root))


# ---------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------
CORE_BASE_URL = settings.DEVBOARD_ISSUE_TRACKER_URL

SUPER_ADMIN_EMAIL = "sgrd.suport@gmail.com"
SUPER_ADMIN_PASSWORD = "stringst"
DEFAULT_USER_PASSWORD = "stringst"

NUM_USERS = 35
NUM_TEAMS = 4

FIRST_NAMES = [
    "Alex",
    "Bogdan",
    "Cristian",
    "Daniel",
    "Elena",
    "Florin",
    "Gabriel",
    "Ioana",
    "Mihai",
    "Radu",
    "Stefan",
    "Vlad",
    "Andreea",
    "Diana",
    "Laura",
    "Maria",
    "Patricia",
    "Raluca",
    "Simona",
    "Valentin",
    "Victor",
    "Adrian",
    "Cosmin",
    "George",
    "Larisa",
    "Monica",
    "Paula",
    "Sorin",
    "Tudor",
    "Alin",
    "Carmen",
    "Denisa",
    "Eduard",
    "Lavinia",
    "Roxana",
    "Silviu",
]

LAST_NAMES = [
    "Popescu",
    "Ionescu",
    "Radu",
    "Dumitrescu",
    "Stoica",
    "Gheorghe",
    "Matei",
    "Ciobanu",
    "Rusu",
    "Munteanu",
    "Constantin",
    "Stan",
    "Dobre",
    "Lupu",
    "Toma",
    "Enache",
    "Florea",
    "Marin",
    "Sandu",
    "Oprea",
    "Voinea",
]

STATIC_FILE_PATH = current_dir / "sample_attachment.txt"
STATIC_FILE_CONTENT = (
    b"DevBoard Project System Specification & Architecture Overview Document."
)


def get_auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def run_seed():
    print(f"🚀 Initializing API Seeding via Core API: {CORE_BASE_URL}")

    # Ensure static text file exists in shared/seed/
    if not STATIC_FILE_PATH.exists():
        STATIC_FILE_PATH.write_bytes(STATIC_FILE_CONTENT)
    file_bytes = STATIC_FILE_PATH.read_bytes()
    file_size = len(file_bytes)

    async with httpx.AsyncClient(timeout=40.0) as client:
        # -------------------------------------------------------------
        # 1. Super Admin Authentication
        # -------------------------------------------------------------
        print("\n[1/7] Authenticating Super Admin...")
        login_res = await client.post(
            f"{CORE_BASE_URL}/api/auth/login/",
            json={"email": SUPER_ADMIN_EMAIL, "password": SUPER_ADMIN_PASSWORD},
        )
        if login_res.status_code != 200:
            raise RuntimeError(
                f"❌ Failed to log in with Super Admin ({SUPER_ADMIN_EMAIL}): "
                f"[{login_res.status_code}] {login_res.text}"
            )

        admin_token = login_res.json()["access_token"]
        admin_headers = get_auth_header(admin_token)
        print("✅ Super Admin authenticated successfully.")

        # -------------------------------------------------------------
        # 2. Bulk User Creation via Admin Endpoint
        # -------------------------------------------------------------
        print(f"\n[2/7] Creating {NUM_USERS} users via Super Admin...")
        created_users = []

        for i in range(1, NUM_USERS + 1):
            email = f"stoicamaria180+{i}@gmail.com"
            fn = FIRST_NAMES[(i - 1) % len(FIRST_NAMES)]
            ln = LAST_NAMES[(i - 1) % len(LAST_NAMES)]
            username = f"{fn.lower()}.{ln.lower()}.{i}"
            phone = f"07{i:08d}"

            payload = {
                "email": email,
                "username": username,
                "first_name": fn,
                "last_name": ln,
                "password": DEFAULT_USER_PASSWORD,
                "phone_number": phone,
                "global_role": "standard",
            }

            res = await client.post(
                f"{CORE_BASE_URL}/api/users/",
                headers=admin_headers,
                json=payload,
            )
            if res.status_code == 201:
                user_id = res.json()["id"]
                created_users.append(
                    {
                        "id": user_id,
                        "email": email,
                        "username": username,
                        "first_name": fn,
                        "last_name": ln,
                    }
                )
            else:
                print(f"⚠️ Warning: Could not create user {email}: {res.text}")

        print(f"✅ Successfully created {len(created_users)} users.")

        # -------------------------------------------------------------
        # 3. Authenticate All Users to Obtain JWTs
        # -------------------------------------------------------------
        print("\n[3/7] Logging in all created users...")
        authenticated_users = []

        for u in created_users:
            res = await client.post(
                f"{CORE_BASE_URL}/api/auth/login/",
                json={"email": u["email"], "password": DEFAULT_USER_PASSWORD},
            )
            if res.status_code == 200:
                u["token"] = res.json()["access_token"]
                authenticated_users.append(u)
            else:
                print(
                    f"❌ Login failed for {u['email']}: {res.status_code} - {res.text}"
                )

        print(f"✅ Successfully authenticated {len(authenticated_users)} users.")
        if len(authenticated_users) < NUM_TEAMS:
            raise RuntimeError("Insufficient authenticated users to populate teams.")

        # -------------------------------------------------------------
        # 4. Form Teams & Add Members
        # -------------------------------------------------------------
        print(f"\n[4/7] Forming {NUM_TEAMS} teams and adding members...")
        teams = []
        user_pool = list(authenticated_users)
        random.shuffle(user_pool)

        chunk_size = len(user_pool) // NUM_TEAMS
        for t_idx in range(NUM_TEAMS):
            team_members = user_pool[t_idx * chunk_size : (t_idx + 1) * chunk_size]
            if t_idx == NUM_TEAMS - 1:
                team_members.extend(user_pool[(t_idx + 1) * chunk_size :])

            owner = team_members[0]
            team_name = f"Engineering Unit {chr(65 + t_idx)}"

            t_res = await client.post(
                f"{CORE_BASE_URL}/api/teams/",
                headers=get_auth_header(owner["token"]),
                json={"name": team_name},
            )
            if t_res.status_code != 201:
                print(f"❌ Failed to create team {team_name}: {t_res.text}")
                continue

            team_id = t_res.json()["id"]

            for m in team_members[1:]:
                role = "admin" if m == team_members[1] else "member"
                await client.post(
                    f"{CORE_BASE_URL}/api/teams/{team_id}/members/",
                    headers=get_auth_header(owner["token"]),
                    json={"email": m["email"], "role": role},
                )

            teams.append(
                {
                    "team_id": team_id,
                    "name": team_name,
                    "owner": owner,
                    "members": team_members,
                }
            )

        print(f"✅ Created {len(teams)} teams with fully distinct rosters.")

        # -------------------------------------------------------------
        # 5. Create Projects & Add Members (Strictly from parent team)
        # -------------------------------------------------------------
        print("\n[5/7] Creating projects and scoping project members to teams...")
        projects = []

        for t in teams:
            owner = t["owner"]
            team_members = t["members"]

            for p_idx in range(1, 3):
                key = f"{t['name'][-1]}{p_idx}"
                name = f"{t['name']} Project {p_idx}"

                p_res = await client.post(
                    f"{CORE_BASE_URL}/api/teams/{t['team_id']}/projects/",
                    headers=get_auth_header(owner["token"]),
                    json={
                        "name": name,
                        "key": key,
                        "description": f"Workspace for {name}",
                    },
                )
                if p_res.status_code != 201:
                    print(f"❌ Failed to create project {name}: {p_res.text}")
                    continue

                project_id = p_res.json()["id"]
                assigned_members = [owner]

                # Assign members strictly from parent team
                for member in team_members[1:]:
                    role = random.choice(["project_admin", "contributor", "viewer"])
                    pm_res = await client.post(
                        f"{CORE_BASE_URL}/api/projects/{project_id}/members/",
                        headers=get_auth_header(owner["token"]),
                        json={"email": member["email"], "role": role},
                    )
                    if pm_res.status_code == 201:
                        assigned_members.append(member)

                projects.append(
                    {
                        "project_id": project_id,
                        "name": name,
                        "key": key,
                        "owner": owner,
                        "members": assigned_members,
                    }
                )

        print(f"✅ Created {len(projects)} projects.")

        # -------------------------------------------------------------
        # 6. Sprints (Completed & Active), Tickets, Comments, Statuses
        # -------------------------------------------------------------
        print(
            "\n[6/7] Creating labels, multi-sprint lifecycle, tickets, and comments..."
        )
        for p in projects:
            owner_auth = get_auth_header(p["owner"]["token"])
            pid = p["project_id"]
            members = p["members"]

            # --- A. Create Labels ---
            labels = []
            label_defs = [
                ("#3B82F6", "backend"),
                ("#10B981", "frontend"),
                ("#EF4444", "bug"),
                ("#8B5CF6", "database"),
                ("#F59E0B", "security"),
            ]
            for col, lbl_name in label_defs:
                l_res = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/labels/",
                    headers=owner_auth,
                    json={"name": lbl_name, "color": col},
                )
                if l_res.status_code == 201:
                    labels.append(l_res.json()["label_id"])

            # --- B. Create Epics (No parent allowed) ---
            epic1_res = await client.post(
                f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                headers=owner_auth,
                json={
                    "type": "epic",
                    "title": f"Authentication & Core Platform - {p['key']}",
                    "description": "Core identity management, security layers, and data pipelines",
                    "priority": "high",
                    "status": "in_progress",
                    "story_points": 21,
                    "assignee_id": p["owner"]["id"],
                    "label_ids": labels[:2],
                },
            )
            epic1_id = epic1_res.json().get("id")

            epic2_res = await client.post(
                f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                headers=owner_auth,
                json={
                    "type": "epic",
                    "title": f"Analytics & Reporting Engine - {p['key']}",
                    "description": "Historical rollups, event sourcing replay, and charts",
                    "priority": "urgent",
                    "status": "in_progress",
                    "story_points": 13,
                    "assignee_id": p["owner"]["id"],
                    "label_ids": [labels[0], labels[3]]
                    if len(labels) > 3
                    else labels[:1],
                },
            )
            epic2_id = epic2_res.json().get("id")

            # --- C. SPRINT 1 (Completed: 100% finished tickets) ---
            s1_res = await client.post(
                f"{CORE_BASE_URL}/api/projects/{pid}/sprints/",
                headers=owner_auth,
                json={
                    "name": "Sprint 1 - Foundation",
                    "goal": "Core DB setup, authentication flow, and base models",
                    "start_date": "2026-08-01",
                    "end_date": "2026-08-14",
                },
            )
            s1_id = s1_res.json().get("sprint_id")
            if s1_id:
                await client.post(
                    f"{CORE_BASE_URL}/api/sprints/{s1_id}/start/", headers=owner_auth
                )

                w1 = random.choice(members)
                t1 = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "story",
                        "title": "JWT Token Generation and Rotation Logic",
                        "priority": "high",
                        "status": "in_progress",
                        "story_points": 5,
                        "parent_id": epic1_id,
                        "sprint_id": s1_id,
                        "assignee_id": w1["id"],
                        "label_ids": [labels[0]],
                    },
                )
                t1_id = t1.json().get("id")

                # Subtask under t1
                w2 = random.choice(members)
                t1_sub = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "subtask",
                        "title": "Add DB Index on Refresh Tokens",
                        "priority": "medium",
                        "status": "to_do",
                        "parent_id": t1_id,
                        "sprint_id": s1_id,
                        "assignee_id": w2["id"],
                    },
                )
                t1_sub_id = t1_sub.json().get("id")

                # Another Task in Sprint 1
                w3 = random.choice(members)
                t2 = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "task",
                        "title": "Setup PostgreSQL Connection Pooling",
                        "priority": "medium",
                        "status": "in_progress",
                        "story_points": 3,
                        "parent_id": epic1_id,
                        "sprint_id": s1_id,
                        "assignee_id": w3["id"],
                        "label_ids": [labels[3]] if len(labels) > 3 else [],
                    },
                )
                t2_id = t2.json().get("id")

                # Mark Sprint 1 tickets DONE
                if t1_sub_id:
                    await client.put(
                        f"{CORE_BASE_URL}/api/tickets/{t1_sub_id}/",
                        headers=get_auth_header(w2["token"]),
                        json={"status": "done"},
                    )
                if t1_id:
                    await client.put(
                        f"{CORE_BASE_URL}/api/tickets/{t1_id}/",
                        headers=get_auth_header(w1["token"]),
                        json={"status": "done"},
                    )
                if t2_id:
                    await client.put(
                        f"{CORE_BASE_URL}/api/tickets/{t2_id}/",
                        headers=get_auth_header(w3["token"]),
                        json={"status": "done"},
                    )

                # Complete Sprint 1
                await client.post(
                    f"{CORE_BASE_URL}/api/sprints/{s1_id}/complete/", headers=owner_auth
                )

            # --- D. SPRINT 2 (Completed: Partial completion to test rollover) ---
            s2_res = await client.post(
                f"{CORE_BASE_URL}/api/projects/{pid}/sprints/",
                headers=owner_auth,
                json={
                    "name": "Sprint 2 - Metrics & Integrations",
                    "goal": "Integration pipeline, audit log aggregation, and reporting endpoints",
                    "start_date": "2026-08-15",
                    "end_date": "2026-08-29",
                },
            )
            s2_id = s2_res.json().get("sprint_id")
            if s2_id:
                await client.post(
                    f"{CORE_BASE_URL}/api/sprints/{s2_id}/start/", headers=owner_auth
                )

                # Finished story
                w4 = random.choice(members)
                t3 = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "story",
                        "title": "Build Integration Event Dispatcher",
                        "priority": "urgent",
                        "status": "in_progress",
                        "story_points": 8,
                        "parent_id": epic2_id,
                        "sprint_id": s2_id,
                        "assignee_id": w4["id"],
                        "label_ids": [labels[0]],
                    },
                )
                t3_id = t3.json().get("id")
                if t3_id:
                    await client.post(
                        f"{CORE_BASE_URL}/api/tickets/{t3_id}/comments/",
                        headers=owner_auth,
                        json={
                            "content": f"@{w4['username']} event dispatcher schemas are verified."
                        },
                    )
                    await client.put(
                        f"{CORE_BASE_URL}/api/tickets/{t3_id}/",
                        headers=get_auth_header(w4["token"]),
                        json={"status": "done"},
                    )

                # Unfinished story (Rolled over to backlog on complete)
                w5 = random.choice(members)
                await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "story",
                        "title": "Automate MongoDB Event Sourcing Landing Zone",
                        "priority": "high",
                        "status": "in_progress",
                        "story_points": 5,
                        "parent_id": epic2_id,
                        "sprint_id": s2_id,
                        "assignee_id": w5["id"],
                        "label_ids": [labels[0]],
                    },
                )

                # Complete Sprint 2
                await client.post(
                    f"{CORE_BASE_URL}/api/sprints/{s2_id}/complete/", headers=owner_auth
                )

            # --- E. SPRINT 3 (Active Sprint: Live in-flight items) ---
            s3_res = await client.post(
                f"{CORE_BASE_URL}/api/projects/{pid}/sprints/",
                headers=owner_auth,
                json={
                    "name": "Sprint 3 - UI & Live Dashboards",
                    "goal": "Frontend dashboard metrics and file upload previews",
                    "start_date": "2026-09-01",
                    "end_date": "2026-09-15",
                },
            )
            s3_id = s3_res.json().get("sprint_id")
            if s3_id:
                await client.post(
                    f"{CORE_BASE_URL}/api/sprints/{s3_id}/start/", headers=owner_auth
                )

                # Active Story
                w6 = random.choice(members)
                t5 = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "story",
                        "title": "Velocity and Burn-Down Chart Visualizations",
                        "priority": "high",
                        "status": "in_progress",
                        "story_points": 8,
                        "parent_id": epic2_id,
                        "sprint_id": s3_id,
                        "assignee_id": w6["id"],
                        "label_ids": [labels[1]],
                    },
                )
                t5_id = t5.json().get("id")

                # Subtask under t5
                w7 = random.choice(members)
                await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "subtask",
                        "title": "Export Chart SVGs to PNG",
                        "priority": "low",
                        "status": "to_do",
                        "parent_id": t5_id,
                        "sprint_id": s3_id,
                        "assignee_id": w7["id"],
                    },
                )

                # Urgent Bug in active sprint
                w8 = random.choice(members)
                bug = await client.post(
                    f"{CORE_BASE_URL}/api/projects/{pid}/tickets/",
                    headers=owner_auth,
                    json={
                        "type": "bug",
                        "title": "Fix Malformed Authorization Header Format",
                        "priority": "urgent",
                        "status": "in_progress",
                        "story_points": 2,
                        "parent_id": epic1_id,
                        "sprint_id": s3_id,
                        "assignee_id": w8["id"],
                        "label_ids": [labels[2]],
                    },
                )
                bug_id = bug.json().get("id")
                if bug_id:
                    await client.post(
                        f"{CORE_BASE_URL}/api/tickets/{bug_id}/comments/",
                        headers=get_auth_header(w8["token"]),
                        json={
                            "content": "Root cause identified in bearer token header parsing."
                        },
                    )

        print("✅ Multiple sprints (completed & active), tickets, and comments seeded.")

        # -------------------------------------------------------------
        # 7. MinIO Upload & Confirmation (Per Project)
        # -------------------------------------------------------------
        print("\n[7/7] Requesting upload URLs, uploading to MinIO, and confirming...")
        for p in projects:
            owner_auth = get_auth_header(p["owner"]["token"])
            pid = p["project_id"]

            # A. Request Presigned Upload URL from Attachments API
            url_res = await client.post(
                f"{CORE_BASE_URL}/api/attachments/upload-url/",
                headers=owner_auth,
                json={
                    "original_filename": f"architecture_{p['key'].lower()}.txt",
                    "declared_content_type": "text/plain",
                    "entity_type": "project",
                    "entity_id": pid,
                    "declared_size_bytes": file_size,
                },
            )
            if url_res.status_code != 201:
                print(
                    f"❌ Failed to obtain upload URL for project {p['key']}: {url_res.text}"
                )
                continue

            upload_payload = url_res.json()
            file_id = upload_payload["file_id"]
            upload_url = upload_payload["upload_url"]

            # B. Upload bytes directly to MinIO via presigned PUT
            put_res = await client.put(
                upload_url,
                content=file_bytes,
                headers={"Content-Type": "text/plain"},
            )
            if put_res.status_code not in (200, 204):
                print(
                    f"❌ Direct MinIO upload failed for {file_id}: status {put_res.status_code}"
                )
                continue

            # C. Confirm Upload with Core API to create EntityAttachment row
            confirm_res = await client.post(
                f"{CORE_BASE_URL}/api/attachments/{file_id}/confirm/",
                headers=owner_auth,
            )
            if confirm_res.status_code != 200:
                print(f"❌ Failed to confirm file upload {file_id}: {confirm_res.text}")

        print("✅ MinIO files uploaded and confirmed across all projects.")

    print("\n🎉 Seeding pipeline completed successfully!")


if __name__ == "__main__":
    asyncio.run(run_seed())
