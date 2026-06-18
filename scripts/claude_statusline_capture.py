#!/usr/bin/env python3
"""Capture safe Claude Code statusline rate-limit metadata for the dashboard.

Claude Code sends this script session JSON on stdin. We persist only the
rate-limit percentages and reset times; no prompts, responses, API keys, or
transcript contents are stored.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OUTPUT_PATH = Path("/media/extHDD/python/ai_credit_usage/data/claude_statusline_snapshot.json")


def main() -> None:
    raw = ""
    try:
        import sys
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}

    rate_limits = payload.get("rate_limits") if isinstance(payload, dict) else None
    model = (payload.get("model") or {}) if isinstance(payload, dict) else {}
    version = payload.get("version") if isinstance(payload, dict) else None

    if isinstance(rate_limits, dict) and rate_limits:
        safe = {
            "schemaVersion": 1,
            "observedAt": datetime.now(timezone.utc).isoformat(),
            "source": "claude_statusline",
            "status": "live",
            "model": {
                "id": model.get("id"),
                "displayName": model.get("display_name"),
            },
            "version": version,
            "rateLimits": {
                "fiveHour": _window(rate_limits.get("five_hour")),
                "sevenDay": _window(rate_limits.get("seven_day")),
            },
        }
        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_PATH.write_text(json.dumps(safe, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(_statusline_text(payload if isinstance(payload, dict) else {}))


def _window(value: object) -> dict[str, Any]:
    data = value if isinstance(value, dict) else {}
    return {
        "usedPercent": data.get("used_percentage"),
        "resetsAt": data.get("resets_at"),
    }


def _statusline_text(payload: dict[str, Any]) -> str:
    model = (payload.get("model") or {}).get("display_name") or "Claude"
    rate_limits = payload.get("rate_limits") or {}
    five_hour = (rate_limits.get("five_hour") or {}).get("used_percentage")
    seven_day = (rate_limits.get("seven_day") or {}).get("used_percentage")
    parts = []
    if five_hour is not None:
        parts.append(f"5h {float(five_hour):.0f}%")
    if seven_day is not None:
        parts.append(f"7d {float(seven_day):.0f}%")
    suffix = " | " + " ".join(parts) if parts else ""
    return f"[{model}]{suffix}"


if __name__ == "__main__":
    main()
