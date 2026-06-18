"""Collect local Codex/Claude usage snapshots from this Mac.

The output is intentionally small and safe to copy to HAWK: no prompts, tokens,
API keys, cookies, or transcript content are included.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CODEX_DIR = Path.home() / ".codex"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=None)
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

    # Claude Code exposes rate limits to statusline scripts, but this collector
    # does not yet have a stable non-interactive statusline invocation.
    snapshot["providers"]["Claude"] = {
        "source": "claude_statusline_pending",
        "status": "missing",
        "message": "Claude live rate limit collector is not connected yet.",
    }

    text = json.dumps(snapshot, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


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


def _json_loads(line: str) -> dict[str, Any] | None:
    try:
        value = json.loads(line)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


if __name__ == "__main__":
    main()

