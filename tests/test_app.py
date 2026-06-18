from dashboard import create_app
from config.settings import Settings
from execution import usage_service
from execution.usage_service import dashboard_snapshot


def test_health_endpoint():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_service_worker_is_root_scoped():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/service-worker.js")

    assert response.status_code == 200
    assert response.headers["Service-Worker-Allowed"] == "/"
    assert b"ai-credit-usage" in response.data


def test_pwa_icons_are_served():
    app = create_app(_settings())
    client = app.test_client()

    for path in [
        "/static/icons/favicon.ico",
        "/static/icons/favicon-32x32.png",
        "/static/icons/apple-touch-icon.png",
        "/static/icons/icon-512x512.png",
    ]:
        response = client.get(path)
        assert response.status_code == 200


def test_login_session_is_long_lived():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/login")
    token = response.text.split('name="_csrf_token" value="')[1].split('"')[0]
    response = client.post(
        "/login",
        data={"email": "demo@example.com", "password": "demo", "_csrf_token": token},
    )

    assert response.status_code == 302
    cookie = response.headers.get("Set-Cookie", "")
    assert "Expires=" in cookie


def test_expired_csrf_returns_fresh_login_form():
    app = create_app(_settings())
    client = app.test_client()

    response = client.post(
        "/login",
        data={"email": "demo@example.com", "password": "demo", "_csrf_token": "stale"},
    )

    assert response.status_code == 400
    assert "Your login form expired" in response.text
    assert 'name="_csrf_token"' in response.text


def test_dashboard_requires_login():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_snapshot_includes_freshness_and_percentages(tmp_path, monkeypatch):
    monkeypatch.setattr(usage_service, "LIVE_SNAPSHOT_PATH", tmp_path / "missing.json")
    snapshot = dashboard_snapshot()

    assert snapshot["currentDateLabel"].startswith("Vandaag")
    assert snapshot["dataMode"] == "Demo placeholder"
    assert snapshot["isLiveData"] is False
    assert snapshot["remainingPercent"]["Codex"] > 0
    assert snapshot["remainingPercent"]["Claude"] > 0
    assert snapshot["dailyLimits"]["Codex"] == 125.0
    assert snapshot["dailyLimits"]["Claude"] == 100.0
    assert snapshot["weeklyLimits"]["Codex"] == 875.0
    assert snapshot["weeklyLimits"]["Claude"] == 700.0


def test_snapshot_does_not_show_future_hours(tmp_path, monkeypatch):
    monkeypatch.setattr(usage_service, "LIVE_SNAPSHOT_PATH", tmp_path / "missing.json")
    snapshot = dashboard_snapshot()
    current_hour = int(snapshot["currentDateLabel"].split("·")[1].split(":")[0])

    for row in snapshot["series"]["hourly"]:
        row_hour = int(row["label"].split(":")[0])
        assert row_hour <= current_hour


def test_snapshot_with_hawk_snapshot_without_provider_data(tmp_path, monkeypatch):
    live_file = tmp_path / "live_usage_snapshot.json"
    live_file.write_text(
        """
        {
          "schemaVersion": 1,
          "providers": {
            "Codex": {"status": "missing"},
            "Claude": {"status": "missing"}
          }
        }
        """,
        encoding="utf-8",
    )
    monkeypatch.setattr(usage_service, "LIVE_SNAPSHOT_PATH", live_file)

    snapshot = dashboard_snapshot()

    assert snapshot["dataMode"] == "HAWK collector not connected"
    assert snapshot["isLiveData"] is False
    assert snapshot["providerStatus"] == {"Codex": "missing", "Claude": "missing"}
    assert snapshot["rateLimits"] == {}
    assert snapshot["series"] == {"hourly": [], "daily": [], "weekly": []}


def test_snapshot_uses_live_codex_file(tmp_path, monkeypatch):
    live_file = tmp_path / "live_usage_snapshot.json"
    live_file.write_text(
        """
        {
          "schemaVersion": 1,
          "providers": {
            "Codex": {
              "status": "live",
              "observedAt": "2026-06-18T09:37:37.549Z",
              "planType": "plus",
              "primary": {
                "usedPercent": 35.0,
                "windowMinutes": 300,
                "resetsAt": 1781791368
              },
              "secondary": {
                "usedPercent": 5.0,
                "windowMinutes": 10080,
                "resetsAt": 1782378168
              }
            }
          }
        }
        """,
        encoding="utf-8",
    )
    monkeypatch.setattr(usage_service, "LIVE_SNAPSHOT_PATH", live_file)

    snapshot = dashboard_snapshot()

    assert snapshot["isLiveData"] is True
    assert snapshot["dataMode"] == "Live HAWK data"
    assert snapshot["rateLimits"]["Codex"]["primaryUsedPercent"] == 35.0
    assert snapshot["rateLimits"]["Codex"]["secondaryUsedPercent"] == 5.0


def test_snapshot_uses_live_claude_file(tmp_path, monkeypatch):
    live_file = tmp_path / "live_usage_snapshot.json"
    live_file.write_text(
        """
        {
          "schemaVersion": 1,
          "providers": {
            "Codex": {"status": "missing"},
            "Claude": {
              "status": "live",
              "observedAt": "2026-06-18T10:15:00+00:00",
              "planType": "claude.ai",
              "primary": {
                "usedPercent": 64.0,
                "windowMinutes": 300,
                "resetsAt": 1781791368
              },
              "secondary": {
                "usedPercent": 75.0,
                "windowMinutes": 10080,
                "resetsAt": 1782378168
              }
            }
          }
        }
        """,
        encoding="utf-8",
    )
    monkeypatch.setattr(usage_service, "LIVE_SNAPSHOT_PATH", live_file)

    snapshot = dashboard_snapshot()

    assert snapshot["isLiveData"] is True
    assert snapshot["dataMode"] == "Live HAWK data"
    assert snapshot["providerStatus"] == {"Codex": "missing", "Claude": "live"}
    assert snapshot["rateLimits"]["Claude"]["primaryUsedPercent"] == 64.0
    assert snapshot["rateLimits"]["Claude"]["secondaryUsedPercent"] == 75.0
    assert snapshot["remainingPercent"]["Claude"] == 25.0


def _settings() -> Settings:
    return Settings(
        secret_key="test",
        database_host="localhost",
        database_port=3306,
        database_name="ai_credit_usage",
        database_user="sa-creditspender",
        database_password="",
        session_cookie_secure=False,
        remember_cookie_secure=False,
        demo_mode=True,
        permanent_session_lifetime_days=3650,
    )
