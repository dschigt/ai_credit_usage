"""Flask application factory."""

from __future__ import annotations

from datetime import timedelta

from flask import Flask, render_template, session

from config.settings import Settings
from dashboard.auth import auth_bp
from dashboard.routes import dashboard_bp
from dashboard.security import CSRFError


def create_app(settings: Settings | None = None) -> Flask:
    """Create and configure the Flask app."""
    app_settings = settings or Settings.from_env()
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.permanent_session_lifetime = timedelta(days=app_settings.permanent_session_lifetime_days)
    app.config.update(
        SECRET_KEY=app_settings.secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=app_settings.session_cookie_secure,
        REMEMBER_COOKIE_SECURE=app_settings.remember_cookie_secure,
        APP_SETTINGS=app_settings,
    )
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error: CSRFError) -> tuple[str, int]:
        session.clear()
        return render_template(
            "login.html",
            error="Your login form expired. Please sign in again.",
        ), 400

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    return app

