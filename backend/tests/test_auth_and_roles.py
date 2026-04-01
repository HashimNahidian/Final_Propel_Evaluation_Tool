def test_health_live(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_bootstrap_login_and_manager_access(client):
    bootstrap = client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Admin",
            "username": "admin_manager",
            "email": "admin@example.com",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    assert bootstrap.status_code == 200, bootstrap.text

    login = client.post(
        "/auth/login",
        json={"username": "admin_manager", "password": "StrongPass123!"},
    )
    assert login.status_code == 200, login.text
    token_payload = login.json()
    assert token_payload["access_token"]
    assert token_payload["refresh_token"]

    me = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token_payload['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["role"] == "MANAGER"

    manager_users = client.get(
        "/manager/users",
        headers={"Authorization": f"Bearer {token_payload['access_token']}"},
    )
    assert manager_users.status_code == 200


def test_refresh_token_rotation(client):
    client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Admin",
            "username": "rotate_manager",
            "email": "rotate@example.com",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    login = client.post(
        "/auth/login",
        json={"username": "rotate_manager", "password": "StrongPass123!"},
    )
    assert login.status_code == 200
    refresh = login.json()["refresh_token"]
    csrf_token = client.cookies.get("propel_csrf")
    assert csrf_token

    refresh_response = client.post(
        "/auth/refresh",
        json={"refresh_token": refresh},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert refresh_response.status_code == 200
    rotated = refresh_response.json()
    assert rotated["access_token"]
    assert rotated["refresh_token"]
    assert rotated["refresh_token"] != refresh

    replay = client.post(
        "/auth/refresh",
        json={"refresh_token": refresh},
        headers={"X-CSRF-Token": client.cookies.get("propel_csrf", csrf_token)},
    )
    assert replay.status_code == 401


def test_cookie_authenticated_requests_require_csrf_for_mutations(client):
    client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Cookie Admin",
            "username": "cookie_manager",
            "email": "cookie@example.com",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    login = client.post(
        "/auth/login",
        json={"username": "cookie_manager", "password": "StrongPass123!"},
    )
    assert login.status_code == 200

    me = client.get("/auth/me")
    assert me.status_code == 200

    blocked = client.post("/manager/levels", json={"name": "Cookie Blocked"})
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "CSRF validation failed"

    csrf_token = client.cookies.get("propel_csrf")
    assert csrf_token
    allowed = client.post(
        "/manager/levels",
        json={"name": "Cookie Allowed"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert allowed.status_code == 200, allowed.text


def test_manager_can_revoke_user_sessions_immediately(client):
    bootstrap = client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Admin",
            "username": "revoke_manager",
            "email": "revoke_manager@example.com",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    assert bootstrap.status_code == 200

    manager_login = client.post(
        "/auth/login",
        json={"username": "revoke_manager", "password": "StrongPass123!"},
    )
    assert manager_login.status_code == 200
    manager_token = manager_login.json()["access_token"]

    csrf_token = client.cookies.get("propel_csrf")
    created = client.post(
        "/manager/users",
        headers={
            "Authorization": f"Bearer {manager_token}",
            "X-CSRF-Token": csrf_token or "",
        },
        json={
            "full_name": "Revoked User",
            "username": "revoked_user",
            "email": "revoked@example.com",
            "password": "StrongPass123!",
            "role": "SUPERVISOR",
            "is_active": True,
        },
    )
    assert created.status_code == 200, created.text
    user_id = created.json()["id"]

    client.cookies.clear()
    user_login = client.post(
        "/auth/login",
        json={"username": "revoked_user", "password": "StrongPass123!"},
    )
    assert user_login.status_code == 200
    revoked_token = user_login.json()["access_token"]

    before = client.get(
        "/supervisor/instructors",
        headers={"Authorization": f"Bearer {revoked_token}"},
    )
    assert before.status_code == 200

    client.cookies.clear()
    manager_login_again = client.post(
        "/auth/login",
        json={"username": "revoke_manager", "password": "StrongPass123!"},
    )
    assert manager_login_again.status_code == 200
    manager_token_again = manager_login_again.json()["access_token"]
    manager_csrf = client.cookies.get("propel_csrf")

    revoke = client.post(
        f"/manager/users/{user_id}/revoke-sessions",
        headers={
            "Authorization": f"Bearer {manager_token_again}",
            "X-CSRF-Token": manager_csrf or "",
        },
    )
    assert revoke.status_code == 200, revoke.text

    after = client.get(
        "/supervisor/instructors",
        headers={"Authorization": f"Bearer {revoked_token}"},
    )
    assert after.status_code == 401


def test_weak_password_is_rejected_on_user_creation(client):
    bootstrap = client.post(
        "/auth/bootstrap-manager",
        json={
            "full_name": "Admin",
            "username": "password_manager",
            "email": "password_manager@example.com",
            "password": "StrongPass123!",
            "role": "MANAGER",
            "is_active": True,
        },
    )
    assert bootstrap.status_code == 200
    login = client.post(
        "/auth/login",
        json={"username": "password_manager", "password": "StrongPass123!"},
    )
    assert login.status_code == 200
    csrf_token = client.cookies.get("propel_csrf")

    weak = client.post(
        "/manager/users",
        headers={
            "Authorization": f"Bearer {login.json()['access_token']}",
            "X-CSRF-Token": csrf_token or "",
        },
        json={
            "full_name": "Weak User",
            "username": "weak_user",
            "email": "weak@example.com",
            "password": "weakpass1",
            "role": "INSTRUCTOR",
            "is_active": True,
        },
    )
    assert weak.status_code == 422
