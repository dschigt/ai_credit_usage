#!/usr/bin/env bash
set -euo pipefail

cd /media/extHDD/python/ai_credit_usage

REMOTE_HOST="${AI_CREDIT_USAGE_REMOTE_HOST:-schigtde@BUCCANEER-3.local}"

.venv/bin/python scripts/collect_local_usage.py \
  --remote-host "${REMOTE_HOST}" \
  --output data/live_usage_snapshot.json \
  > logs/usage-collector.log 2>&1

