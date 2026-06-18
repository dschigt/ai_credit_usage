"""Authentication routes."""

from __future__ import annotations

import os

from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

from dashboard.security import csrf_token, password_matches, validate_csrf


auth_bp = Blueprint("auth", __name__)


@auth_bp.app_context_processor
def inject_security_helpers() -> dict[str, object]:
    return {"csrf_token": csrf_token}


@auth_bp.get("/login")
def login() -> str:
    return render_template("login.html", error=None)


@auth_bp.post("/login")
def login_post() -> object:
    validate_csrf()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    remember = request.form.get("remember") == "on"

    settings = current_app.config["APP_SETTINGS"]
    configured_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    configured_hash = os.getenv("ADMIN_PASSWORD_HASH", "")

    demo_ok = settings.demo_mode and email == "demo@example.com" and password == "demo"
    configured_ok = configured_email == email and password_matches(configured_hash, password)

    if not demo_ok and not configured_ok:
        return render_template("login.html", error="Invalid credentials"), 401

    session.clear()
    session.permanent = remember
    session["user_email"] = email
    session["tenant_slug"] = "personal"
    return redirect(url_for("dashboard.index"))


@auth_bp.post("/logout")
def logout() -> object:
    validate_csrf()
    session.clear()
    return redirect(url_for("auth.login"))

