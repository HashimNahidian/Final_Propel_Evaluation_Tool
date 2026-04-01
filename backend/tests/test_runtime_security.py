from dataclasses import replace
from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).resolve().parents[1]))

import main


def test_validate_runtime_configuration_rejects_insecure_production(monkeypatch):
    monkeypatch.setattr(
        main,
        "settings",
        replace(
            main.settings,
            app_env="production",
            auth_cookie_secure=False,
        ),
    )

    try:
        main.validate_runtime_configuration()
        assert False, "Expected insecure production configuration to be rejected"
    except RuntimeError as exc:
        assert "AUTH_COOKIE_SECURE must be true in production" in str(exc)


def test_request_body_limit_returns_413(client: TestClient):
    oversized_notes = "x" * (main.settings.max_request_size_bytes + 1)
    response = client.post(
        "/auth/login",
        json={"username": oversized_notes, "password": "bad-pass"},
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "Request body too large"


def test_untrusted_host_is_rejected(client: TestClient):
    response = client.get("/health/live", headers={"Host": "evil.example.com"})
    assert response.status_code == 400
