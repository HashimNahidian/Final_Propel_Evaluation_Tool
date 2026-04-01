from datetime import date

from fastapi.testclient import TestClient


def bootstrap_manager(client: TestClient) -> dict:
    response = client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Manager User",
            "username": "manager_user",
            "email": "manager@test.local",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def login(client: TestClient, username: str, password: str) -> str:
    client.cookies.clear()
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def create_user(client: TestClient, token: str, *, full_name: str, username: str, role: str) -> dict:
    response = client.post(
        "/manager/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": full_name,
            "username": username,
            "email": f"{username}@test.local",
            "password": "StrongPass123!",
            "role": role,
            "is_active": True,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_supervisor_can_save_attendance_and_unmarked_rows_are_not_scheduled(client: TestClient) -> None:
    bootstrap_manager(client)
    manager_token = login(client, "manager_user", "StrongPass123!")
    supervisor = create_user(
        client,
        manager_token,
        full_name="Supervisor User",
        username="supervisor_user",
        role="SUPERVISOR",
    )
    instructor_a = create_user(
        client,
        manager_token,
        full_name="Instructor A",
        username="instructor_a",
        role="INSTRUCTOR",
    )
    create_user(
        client,
        manager_token,
        full_name="Instructor B",
        username="instructor_b",
        role="INSTRUCTOR",
    )

    supervisor_token = login(client, "supervisor_user", "StrongPass123!")
    attendance_date = date(2026, 3, 31).isoformat()
    save_response = client.put(
        f"/supervisor/attendance?attendance_date={attendance_date}",
        headers={"Authorization": f"Bearer {supervisor_token}"},
        json={
            "entries": [
                {
                    "instructor_id": instructor_a["id"],
                    "status": "PRESENT",
                    "notes": "On deck at opening bell.",
                }
            ]
        },
    )
    assert save_response.status_code == 200, save_response.text
    saved = save_response.json()
    assert len(saved) == 1
    assert saved[0]["status"] == "PRESENT"

    roster_response = client.get(
        f"/supervisor/attendance?attendance_date={attendance_date}",
        headers={"Authorization": f"Bearer {supervisor_token}"},
    )
    assert roster_response.status_code == 200, roster_response.text
    roster = roster_response.json()
    assert len(roster) == 2
    present_row = next(item for item in roster if item["instructor_name"] == "Instructor A")
    not_scheduled_row = next(item for item in roster if item["instructor_name"] == "Instructor B")
    assert present_row["derived_status"] == "PRESENT"
    assert present_row["status"] == "PRESENT"
    assert present_row["supervisor_id"] == supervisor["id"]
    assert not_scheduled_row["derived_status"] == "NOT_SCHEDULED"
    assert not_scheduled_row["status"] is None


def test_manager_attendance_view_includes_derived_not_scheduled_rows(client: TestClient) -> None:
    bootstrap_manager(client)
    manager_token = login(client, "manager_user", "StrongPass123!")
    create_user(
        client,
        manager_token,
        full_name="Supervisor User",
        username="supervisor_user",
        role="SUPERVISOR",
    )
    instructor_a = create_user(
        client,
        manager_token,
        full_name="Instructor A",
        username="instructor_a",
        role="INSTRUCTOR",
    )
    instructor_b = create_user(
        client,
        manager_token,
        full_name="Instructor B",
        username="instructor_b",
        role="INSTRUCTOR",
    )

    supervisor_token = login(client, "supervisor_user", "StrongPass123!")
    attendance_date = date(2026, 3, 31).isoformat()
    save_response = client.put(
        f"/supervisor/attendance?attendance_date={attendance_date}",
        headers={"Authorization": f"Bearer {supervisor_token}"},
        json={"entries": [{"instructor_id": instructor_a["id"], "status": "LATE", "notes": "Traffic delay."}]},
    )
    assert save_response.status_code == 200, save_response.text

    manager_view_response = client.get(
        f"/manager/attendance?date_from={attendance_date}&date_to={attendance_date}",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert manager_view_response.status_code == 200, manager_view_response.text
    rows = manager_view_response.json()
    assert len(rows) == 2

    late_row = next(item for item in rows if item["instructor_id"] == instructor_a["id"])
    not_scheduled_row = next(item for item in rows if item["instructor_id"] == instructor_b["id"])
    assert late_row["derived_status"] == "LATE"
    assert late_row["status"] == "LATE"
    assert late_row["supervisor_name"] == "Supervisor User"
    assert not_scheduled_row["derived_status"] == "NOT_SCHEDULED"
    assert not_scheduled_row["supervisor_name"] is None

    status_filter_response = client.get(
        f"/manager/attendance?date_from={attendance_date}&date_to={attendance_date}&status=NOT_SCHEDULED",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert status_filter_response.status_code == 200, status_filter_response.text
    filtered_rows = status_filter_response.json()
    assert len(filtered_rows) == 1
    assert filtered_rows[0]["instructor_id"] == instructor_b["id"]
    assert filtered_rows[0]["derived_status"] == "NOT_SCHEDULED"
