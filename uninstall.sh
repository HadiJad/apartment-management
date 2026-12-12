#!/usr/bin/env bash
# ============================================================
# Apartment Management - uninstall
# ------------------------------------------------------------
# By default only the service is removed; data (db.sqlite3,
# media/) is left untouched.
#
# To also remove the virtual environment and static files:
#   bash uninstall.sh --purge
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
else
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
fi
VENV_DIR="${VENV_DIR:-$SCRIPT_DIR/venv}"

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
PURGE=0

for arg in "$@"; do
    case "$arg" in
        --purge|-p) PURGE=1 ;;
        *) echo "[!] Unknown option: $arg"; exit 1 ;;
    esac
done

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    echo "==> Stopping and disabling the service"
    $SUDO systemctl stop "$SERVICE_NAME" || true
    $SUDO systemctl disable "$SERVICE_NAME" || true
fi

if [ -f "$SERVICE_PATH" ]; then
    echo "==> Removing service file"
    $SUDO rm -f "$SERVICE_PATH"
    $SUDO systemctl daemon-reload || true
fi

if [ "$PURGE" -eq 1 ]; then
    echo "==> Removing virtual environment and static files (data is preserved)"
    rm -rf "$VENV_DIR" "$PROJECT_DIR/staticfiles"
fi

echo "[ok] Uninstall complete."
echo "Note: db.sqlite3, media/ and .env were not removed."
