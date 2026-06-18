"""Credit usage aggregation service."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


LOCAL_TZ = ZoneInfo("Europe/Amsterdam")
LIVE_SNAPSHOT_PATH = Path("data/live_usage_snapshot.json")


def dashboard_snapshot() -> dict[str, object]:
    """Return dashboard data.

    The first deploy serves safe fixture data until MariaDB credentials and
    ingestion sources are configured in `/etc/ai_credit_usage.env`.
    """
    providers = ["Codex", "Claude"]
    now = datetime.now(LOCAL_TZ)
    hourly_fixture = [
        {"label": "08:00", "Codex": 2.4, "Claude": 1.2},
        {"label": "09:00", "Codex": 3.1, "Claude": 2.0},
        {"label": "10:00", "Codex": 1.8, "Claude": 2.7},
        {"label": "11:00", "Codex": 4.2, "Claude": 1.9},
        {"label": "12:00", "Codex": 2.9, "Claude": 3.4},
        {"label": "13:00", "Codex": 3.6, "Claude": 2.5},
    ]
    hourly = _without_future_hours(hourly_fixture, now)
    daily = [
        {"label": "Mon", "Codex": 18.4, "Claude": 14.2},
        {"label": "Tue", "Codex": 23.1, "Claude": 19.8},
        {"label": "Wed", "Codex": 16.7, "Claude": 22.4},
        {"label": "Thu", "Codex": 27.3, "Claude": 18.5},
    ]
    weekly = [
        {"label": "W23", "Codex": 96.2, "Claude": 84.5},
        {"label": "W24", "Codex": 111.8, "Claude": 90.3},
        {"label": "W25", "Codex": 86.4, "Claude": 77.6},
    ]
    daily_limits = {"Codex": 125.0, "Claude": 100.0}
    weekly_limits = _weekly_limits(daily_limits)
    remaining = {"Codex": 428.5, "Claude": 312.0}
    totals = {
        "Codex": float(_sum_series(daily, "Codex")),
        "Claude": float(_sum_series(daily, "Claude")),
    }
    snapshot = {
        "providers": providers,
        "currentDateLabel": f"Vandaag · {now.strftime('%H:%M')}",
        "lastUpdated": now.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "dataMode": "Demo placeholder",
        "isLiveData": False,
        "dataFreshness": (
            "Nog niet verbonden met echte Codex/Claude usage. "
            "Percentages zijn voorbeeldberekeningen."
        ),
        "refreshIntervalSeconds": 60,
        "remainingCredits": remaining,
        "remainingPercent": _remaining_percentages(remaining, totals),
        "dailyLimits": daily_limits,
        "weeklyLimits": weekly_limits,
        "extraCredits": [
            {"provider": "Codex", "amount": 120, "type": "reset", "date": "2026-06-17"},
            {"provider": "Claude", "amount": 50, "type": "manual correction", "date": "2026-06-18"},
        ],
        "series": {"hourly": hourly, "daily": daily, "weekly": weekly},
        "totals": totals,
    }
    live_snapshot = _load_live_snapshot()
    if live_snapshot:
        _apply_live_snapshot(snapshot, live_snapshot, now)
    return snapshot


def _sum_series(rows: list[dict[str, object]], key: str) -> Decimal:
    return sum((Decimal(str(row[key])) for row in rows), Decimal("0"))


def _without_future_hours(
    rows: list[dict[str, object]], now: datetime
) -> list[dict[str, object]]:
    """Return hourly rows that are not in the future for the local day."""
    filtered = []
    for row in rows:
        hour = int(str(row["label"]).split(":", maxsplit=1)[0])
        if hour <= now.hour:
            filtered.append(row)
    return filtered


def _remaining_percentages(
    remaining: dict[str, float], used_this_week: dict[str, float]
) -> dict[str, float]:
    percentages = {}
    for provider, amount in remaining.items():
        total_available = Decimal(str(amount)) + Decimal(str(used_this_week[provider]))
        if total_available <= 0:
            percentages[provider] = 0.0
            continue
        percentages[provider] = float((Decimal(str(amount)) / total_available) * 100)
    return percentages


def _weekly_limits(daily_limits: dict[str, float]) -> dict[str, float]:
    return {
        provider: float(Decimal(str(limit)) * Decimal("7"))
        for provider, limit in daily_limits.items()
    }


def _load_live_snapshot() -> dict[str, Any] | None:
    if not LIVE_SNAPSHOT_PATH.exists():
        return None
    try:
        data = json.loads(LIVE_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _apply_live_snapshot(
    dashboard: dict[str, Any], live_snapshot: dict[str, Any], now: datetime
) -> None:
    providers = live_snapshot.get("providers") or {}
    provider_status = {
        provider: (providers.get(provider) or {}).get("status", "missing")
        for provider in dashboard["providers"]
    }
    live_providers = [
        provider for provider, status in provider_status.items() if status == "live"
    ]
    dashboard["providerStatus"] = provider_status
    dashboard["liveProviders"] = live_providers
    dashboard["extraCredits"] = []

    codex = providers.get("Codex") or {}
    if codex.get("status") != "live":
        dashboard["dataMode"] = "HAWK collector not connected"
        dashboard["isLiveData"] = False
        dashboard["lastUpdated"] = now.strftime("%Y-%m-%d %H:%M:%S %Z")
        dashboard["dataFreshness"] = (
            "Collector draait op HAWK, maar HAWK heeft nog geen verbonden "
            "Codex/Claude provider-state. Geen voorbeeldverbruik wordt als echt getoond."
        )
        dashboard["rateLimits"] = {}
        dashboard["series"] = {"hourly": [], "daily": [], "weekly": []}
        return

    primary = codex.get("primary") or {}
    secondary = codex.get("secondary") or {}
    primary_used = _number(primary.get("usedPercent"))
    weekly_used = _number(secondary.get("usedPercent"))
    if primary_used is None and weekly_used is None:
        dashboard["dataMode"] = "HAWK collector not connected"
        dashboard["isLiveData"] = False
        dashboard["dataFreshness"] = "HAWK vond Codex provider-state, maar zonder bruikbare rate-limit percentages."
        dashboard["rateLimits"] = {}
        dashboard["series"] = {"hourly": [], "daily": [], "weekly": []}
        return

    dashboard["dataMode"] = "Live HAWK data"
    dashboard["isLiveData"] = True
    dashboard["lastUpdated"] = _format_observed_at(codex.get("observedAt"), now)
    dashboard["dataFreshness"] = (
        "Codex wordt op HAWK uit HAWK provider-state gelezen. "
        "Claude live collector is nog niet aangesloten."
    )
    dashboard["rateLimits"] = {
        "Codex": {
            "primaryUsedPercent": primary_used,
            "primaryRemainingPercent": _remaining(primary_used),
            "primaryWindowMinutes": primary.get("windowMinutes"),
            "primaryResetsAt": primary.get("resetsAt"),
            "secondaryUsedPercent": weekly_used,
            "secondaryRemainingPercent": _remaining(weekly_used),
            "secondaryWindowMinutes": secondary.get("windowMinutes"),
            "secondaryResetsAt": secondary.get("resetsAt"),
            "planType": codex.get("planType"),
            "observedAt": codex.get("observedAt"),
        }
    }
    dashboard["series"] = {"hourly": [], "daily": [], "weekly": []}
    if weekly_used is not None:
        dashboard["totals"]["Codex"] = weekly_used
        dashboard["weeklyLimits"]["Codex"] = 100.0
    if primary_used is not None:
        dashboard["dailyLimits"]["Codex"] = 100.0
    if weekly_used is not None:
        dashboard["remainingPercent"]["Codex"] = max(0.0, 100.0 - weekly_used)
        dashboard["remainingCredits"]["Codex"] = max(0.0, 100.0 - weekly_used)

def _number(value: object) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _remaining(used_percent: float | None) -> float | None:
    if used_percent is None:
        return None
    return max(0.0, 100.0 - used_percent)


def _format_observed_at(value: object, fallback: datetime) -> str:
    if not isinstance(value, str) or not value:
        return fallback.strftime("%Y-%m-%d %H:%M:%S %Z")
    try:
        observed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return str(value)
    return observed.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
