from dashboard import create_app
from config.settings import Settings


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

