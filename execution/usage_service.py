"""Credit usage aggregation service."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo


LOCAL_TZ = ZoneInfo("Europe/Amsterdam")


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
    return {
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
