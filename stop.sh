#!/usr/bin/env bash
# ============================================================
# توقف سرویس سامانه مدیریت ساختمان
# ============================================================
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    $SUDO systemctl stop "$SERVICE_NAME"
    echo "[ok] سرویس ${SERVICE_NAME} متوقف شد."
else
    echo "[!] سرویس ${SERVICE_NAME} نصب نشده است."
    exit 1
fi
