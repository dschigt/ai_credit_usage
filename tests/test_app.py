from dashboard import create_app
from config.settings import Settings
from execution.usage_service import dashboard_snapshot


def test_health_endpoint():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_dashboard_requires_login():
    app = create_app(_settings())
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_snapshot_includes_freshness_and_percentages():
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


def test_snapshot_does_not_show_future_hours():
    snapshot = dashboard_snapshot()
    current_hour = int(snapshot["currentDateLabel"].split("·")[1].split(":")[0])

    for row in snapshot["series"]["hourly"]:
        row_hour = int(row["label"].split(":")[0])
        assert row_hour <= current_hour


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
    )
