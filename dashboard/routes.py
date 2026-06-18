"""Dashboard and API routes."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, render_template, send_from_directory

from dashboard.security import login_required
from execution.usage_service import dashboard_snapshot


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/health")
def health() -> object:
    return jsonify({"service": "ai_credit_usage", "status": "ok"})


@dashboard_bp.get("/")
@login_required
def index() -> str:
    return render_template("dashboard.html", snapshot=dashboard_snapshot())


@dashboard_bp.get("/api/dashboard")
@login_required
def api_dashboard() -> object:
    return jsonify(dashboard_snapshot())



@dashboard_bp.get("/service-worker.js")
def service_worker() -> object:
    response = send_from_directory(current_app.static_folder, "service-worker.js")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response
