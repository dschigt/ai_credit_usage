"""Run dependency-light smoke tests without pytest."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import Settings
from dashboard import create_app


def main() -> None:
    app = create_app(
        Settings(
            secret_key="smoke-test",
            database_host="localhost",
            database_port=3306,
            database_name="ai_credit_usage",
            database_user="sa-creditspender",
            database_password="",
            session_cookie_secure=False,
            remember_cookie_secure=False,
            demo_mode=True,
        )
    )
    client = app.test_client()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json["status"] == "ok"

    dashboard = client.get("/")
    assert dashboard.status_code == 302
    assert "/login" in dashboard.headers["Location"]
    print("smoke tests passed")


if __name__ == "__main__":
    main()
