#!/usr/bin/env bash
set -euo pipefail

cd /media/extHDD/python/ai_credit_usage

.venv/bin/python scripts/collect_local_usage.py \
  --output data/live_usage_snapshot.json \
  > logs/usage-collector.log 2>&1
