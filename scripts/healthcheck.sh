#!/usr/bin/env bash

APP_NAME="ai_credit_usage"
URL="http://127.0.0.1:5009"

if ! systemctl is-active --quiet "${APP_NAME}"; then
    echo "Service down. Restarting..."
    sudo systemctl restart "${APP_NAME}"
fi

if ! curl -fsS "${URL}" > /dev/null; then
    echo "HTTP check failed. Restarting service..."
    sudo systemctl restart "${APP_NAME}"
fi
