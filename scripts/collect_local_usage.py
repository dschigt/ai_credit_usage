"""Collect Codex/Claude usage snapshots on HAWK.

The output intentionally includes only rate-limit metadata: no prompts, API
keys, cookies, or transcript content.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CODEX_DIR = Path.home() / ".codex"
CLAUDE_STATUSLINE_PATH = Path("data/claude_statusline_snapshot.json")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/live_usage_snapshot.json"))
    parser.add_argument("--history", type=Path, default=Path("data/live_usage_history.jsonl"))
    args = parser.parse_args()

    snapshot = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "providers": {},
    }
    codex = latest_codex_rate_limits()
    if codex:
        snapshot["providers"]["Codex"] = codex
    else:
        snapshot["providers"]["Codex"] = {
            "source": "local_codex_jsonl",
            "status": "missing",
            "message": "No Codex rate_limits record found in ~/.codex.",
        }

    claude = latest_claude_rate_limits()
    if claude:
        snapshot["providers"]["Claude"] = claude
    else:
        snapshot["providers"]["Claude"] = {
            "source": "claude_statusline",
            "status": "missing",
            "message": "No Claude rate_limits captured yet. Log in and run Claude Code on HAWK once.",
        }

    text = json.dumps(snapshot, indent=2, sort_keys=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text + "\n", encoding="utf-8")
    append_history(args.history, snapshot)
    print(text)


def append_history(path: Path, snapshot: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(snapshot, sort_keys=True) + "\n")


def latest_codex_rate_limits() -> dict[str, Any] | None:
    latest: tuple[str, str, dict[str, Any]] | None = None
    for path in CODEX_DIR.glob("**/*.jsonl"):
        try:
            with path.open("r", encoding="utf-8", errors="ignore") as handle:
                for line in handle:
                    if '"rate_limits"' not in line:
                        continue
                    record = _json_loads(line)
                    if not record:
                        continue
                    rate_limits = (record.get("payload") or {}).get("rate_limits")
                    if not rate_limits:
                        continue
                    timestamp = str(record.get("timestamp") or "")
                    if latest is None or timestamp > latest[0]:
                        latest = (timestamp, str(path), rate_limits)
        except OSError:
            continue
    if latest is None:
        return None

    timestamp, path, rate_limits = latest
    primary = rate_limits.get("primary") or {}
    secondary = rate_limits.get("secondary") or {}
    return {
        "source": "local_codex_jsonl",
        "status": "live",
        "observedAt": timestamp,
        "sourcePath": path,
        "planType": rate_limits.get("plan_type"),
        "primary": {
            "usedPercent": primary.get("used_percent"),
            "windowMinutes": primary.get("window_minutes"),
            "resetsAt": primary.get("resets_at"),
        },
        "secondary": {
            "usedPercent": secondary.get("used_percent"),
            "windowMinutes": secondary.get("window_minutes"),
            "resetsAt": secondary.get("resets_at"),
        },
    }


def latest_claude_rate_limits() -> dict[str, Any] | None:
    try:
        data = json.loads(CLAUDE_STATUSLINE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("status") != "live":
        return None

    rate_limits = data.get("rateLimits") if isinstance(data.get("rateLimits"), dict) else {}
    five_hour = rate_limits.get("fiveHour") if isinstance(rate_limits.get("fiveHour"), dict) else {}
    seven_day = rate_limits.get("sevenDay") if isinstance(rate_limits.get("sevenDay"), dict) else {}
    if five_hour.get("usedPercent") is None and seven_day.get("usedPercent") is None:
        return None

    return {
        "source": "claude_statusline",
        "status": "live",
        "observedAt": data.get("observedAt"),
        "planType": "claude.ai",
        "model": data.get("model"),
        "version": data.get("version"),
        "primary": {
            "usedPercent": five_hour.get("usedPercent"),
            "windowMinutes": 300,
            "resetsAt": five_hour.get("resetsAt"),
        },
        "secondary": {
            "usedPercent": seven_day.get("usedPercent"),
            "windowMinutes": 10080,
            "resetsAt": seven_day.get("resetsAt"),
        },
    }


def _json_loads(line: str) -> dict[str, Any] | None:
    try:
        value = json.loads(line)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


if __name__ == "__main__":
    main()
