#!/usr/bin/env bash
# ============================================================
# Apartment Management - restart service
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
else
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
fi
SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    $SUDO systemctl restart "$SERVICE_NAME"
    sleep 1
    $SUDO systemctl --no-pager --full status "$SERVICE_NAME" | head -20 || true
else
    echo "[!] Service ${SERVICE_NAME} is not installed. Run install.sh first."
    echo "    Project directory: $PROJECT_DIR"
    exit 1
fi
