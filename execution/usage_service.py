"""Credit usage aggregation service."""

from __future__ import annotations

from decimal import Decimal


def dashboard_snapshot() -> dict[str, object]:
    """Return dashboard data.

    The first deploy serves safe fixture data until MariaDB credentials and
    ingestion sources are configured in `/etc/ai_credit_usage.env`.
    """
    providers = ["Codex", "Claude"]
    hourly = [
        {"label": "08:00", "Codex": 2.4, "Claude": 1.2},
        {"label": "09:00", "Codex": 3.1, "Claude": 2.0},
        {"label": "10:00", "Codex": 1.8, "Claude": 2.7},
        {"label": "11:00", "Codex": 4.2, "Claude": 1.9},
        {"label": "12:00", "Codex": 2.9, "Claude": 3.4},
        {"label": "13:00", "Codex": 3.6, "Claude": 2.5},
    ]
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
    return {
        "providers": providers,
        "remainingCredits": {"Codex": 428.5, "Claude": 312.0},
        "extraCredits": [
            {"provider": "Codex", "amount": 120, "type": "reset", "date": "2026-06-17"},
            {"provider": "Claude", "amount": 50, "type": "manual correction", "date": "2026-06-18"},
        ],
        "series": {"hourly": hourly, "daily": daily, "weekly": weekly},
        "totals": {
            "Codex": float(_sum_series(daily, "Codex")),
            "Claude": float(_sum_series(daily, "Claude")),
        },
    }


def _sum_series(rows: list[dict[str, object]], key: str) -> Decimal:
    return sum((Decimal(str(row[key])) for row in rows), Decimal("0"))

