#!/usr/bin/env bash
# ============================================================
# راه‌اندازی مجدد سرویس سامانه مدیریت ساختمان
# ============================================================
set -euo pipefail

SERVICE_NAME="django_apratment.service"

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    $SUDO systemctl restart "$SERVICE_NAME"
    sleep 1
    $SUDO systemctl --no-pager --full status "$SERVICE_NAME" | head -20 || true
else
    echo "[!] سرویس ${SERVICE_NAME} نصب نشده است. ابتدا install.sh را اجرا کنید."
    exit 1
fi
