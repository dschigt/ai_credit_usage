"""Credit usage aggregation service."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


LOCAL_TZ = ZoneInfo("Europe/Amsterdam")
LIVE_SNAPSHOT_PATH = Path("data/live_usage_snapshot.json")
LIVE_HISTORY_PATH = Path("data/live_usage_history.jsonl")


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
    dashboard["series"] = {"hourly": [], "daily": [], "weekly": []}

    rate_limits: dict[str, Any] = {}
    observed_values = []
    for provider in dashboard["providers"]:
        provider_data = providers.get(provider) or {}
        if provider_data.get("status") != "live":
            continue
        primary = provider_data.get("primary") or {}
        secondary = provider_data.get("secondary") or {}
        primary_used = _number(primary.get("usedPercent"))
        weekly_used = _number(secondary.get("usedPercent"))
        if primary_used is None and weekly_used is None:
            continue
        secondary_window_minutes = secondary.get("windowMinutes")
        secondary_resets_at = secondary.get("resetsAt")
        rate_limits[provider] = {
            "primaryUsedPercent": primary_used,
            "primaryRemainingPercent": _remaining(primary_used),
            "primaryWindowMinutes": primary.get("windowMinutes"),
            "primaryResetsAt": primary.get("resetsAt"),
            "secondaryUsedPercent": weekly_used,
            "secondaryRemainingPercent": _remaining(weekly_used),
            "secondaryWindowMinutes": secondary_window_minutes,
            "secondaryResetsAt": secondary_resets_at,
            "secondaryWindow": _window_bounds(secondary_resets_at, secondary_window_minutes),
            "planType": provider_data.get("planType"),
            "observedAt": provider_data.get("observedAt"),
        }
        if provider_data.get("observedAt"):
            observed_values.append(str(provider_data.get("observedAt")))
        if weekly_used is not None:
            dashboard["totals"][provider] = weekly_used
            dashboard["weeklyLimits"][provider] = 100.0
            dashboard["remainingPercent"][provider] = max(0.0, 100.0 - weekly_used)
            dashboard["remainingCredits"][provider] = max(0.0, 100.0 - weekly_used)
        if primary_used is not None:
            dashboard["dailyLimits"][provider] = 100.0

    if not rate_limits:
        dashboard["dataMode"] = "HAWK collector not connected"
        dashboard["isLiveData"] = False
        dashboard["lastUpdated"] = now.strftime("%Y-%m-%d %H:%M:%S %Z")
        dashboard["dataFreshness"] = (
            "Collector draait op HAWK, maar HAWK heeft nog geen verbonden "
            "Codex/Claude provider-state. Geen voorbeeldverbruik wordt als echt getoond."
        )
        dashboard["rateLimits"] = {}
        return

    dashboard["dataMode"] = "Live HAWK data"
    dashboard["isLiveData"] = True
    dashboard["rateLimits"] = rate_limits
    dashboard["liveSeries"] = {"hourly": True, "daily": True, "weekly": True}
    dashboard["series"] = _history_series(live_snapshot)
    latest_observed = max(observed_values) if observed_values else None
    dashboard["lastUpdated"] = _format_observed_at(latest_observed, now)
    live_text = ", ".join(sorted(rate_limits))
    missing_text = ", ".join(
        provider for provider in dashboard["providers"] if provider not in rate_limits
    )
    if missing_text:
        dashboard["dataFreshness"] = (
            f"Live HAWK provider-state voor {live_text}. "
            f"Nog niet verbonden: {missing_text}."
        )
    else:
        dashboard["dataFreshness"] = f"Live HAWK provider-state voor {live_text}."

def _window_bounds(resets_at: object, window_minutes: object) -> dict[str, str] | None:
    reset_ts = _number(resets_at)
    minutes = _number(window_minutes)
    if reset_ts is None or minutes is None:
        return None
    end = datetime.fromtimestamp(reset_ts, tz=timezone.utc).astimezone(LOCAL_TZ)
    start = end - timedelta(minutes=minutes)
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "label": f"{start.strftime('%d-%m-%Y %H:%M')} -> {end.strftime('%d-%m-%Y %H:%M')}",
    }


def _history_series(current_snapshot: dict[str, Any]) -> dict[str, list[dict[str, object]]]:
    rows = _load_history_rows()
    rows.append(current_snapshot)
    return {
        "hourly": _latest_percent_by_bucket(rows, "%H:00", "primary", limit=12),
        "daily": _latest_percent_by_bucket(rows, "%a", "secondary", limit=7),
        "weekly": _latest_percent_by_bucket(rows, "W%V", "secondary", limit=8),
    }


def _load_history_rows() -> list[dict[str, Any]]:
    if not LIVE_HISTORY_PATH.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        lines = LIVE_HISTORY_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines[-2000:]:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _latest_percent_by_bucket(
    snapshots: list[dict[str, Any]], bucket_format: str, window: str, limit: int
) -> list[dict[str, object]]:
    buckets: dict[str, dict[str, object]] = {}
    order: list[str] = []
    for snapshot in snapshots:
        generated_at = snapshot.get("generatedAt")
        observed = _parse_datetime(str(generated_at or ""))
        if observed is None:
            continue
        label = observed.astimezone(LOCAL_TZ).strftime(bucket_format)
        if label not in buckets:
            buckets[label] = {"label": label}
            order.append(label)
        providers = snapshot.get("providers") or {}
        if not isinstance(providers, dict):
            continue
        for provider, provider_data in providers.items():
            if not isinstance(provider_data, dict) or provider_data.get("status") != "live":
                continue
            window_data = provider_data.get(window) or {}
            if not isinstance(window_data, dict):
                continue
            value = _number(window_data.get("usedPercent"))
            if value is not None:
                buckets[label][str(provider)] = value
    return [buckets[label] for label in order[-limit:]]


def _parse_datetime(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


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
