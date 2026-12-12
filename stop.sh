#!/usr/bin/env bash
# ============================================================
# Apartment Management - stop service
# ============================================================
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    $SUDO systemctl stop "$SERVICE_NAME"
    echo "[ok] Service ${SERVICE_NAME} stopped."
else
    echo "[!] Service ${SERVICE_NAME} is not installed."
    exit 1
fi
