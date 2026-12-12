#!/usr/bin/env bash
# ============================================================
# حذف نصب سامانه مدیریت ساختمان
# ------------------------------------------------------------
# به‌صورت پیش‌فرض فقط سرویس حذف می‌شود و داده‌ها (db.sqlite3،
# media) دست‌نخورده می‌مانند.
#
# برای حذف کامل محیط مجازی و فایل‌های استاتیک:
#   bash uninstall.sh --purge
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
else
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
fi
VENV_DIR="${VENV_DIR:-$PROJECT_DIR/venv}"

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
PURGE=0

for arg in "$@"; do
    case "$arg" in
        --purge|-p) PURGE=1 ;;
        *) echo "[!] گزینه ناشناخته: $arg"; exit 1 ;;
    esac
done

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

if systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"; then
    echo "==> توقف و غیرفعال‌سازی سرویس"
    $SUDO systemctl stop "$SERVICE_NAME" || true
    $SUDO systemctl disable "$SERVICE_NAME" || true
fi

if [ -f "$SERVICE_PATH" ]; then
    echo "==> حذف فایل سرویس"
    $SUDO rm -f "$SERVICE_PATH"
    $SUDO systemctl daemon-reload || true
fi

if [ "$PURGE" -eq 1 ]; then
    echo "==> حذف محیط مجازی و فایل‌های استاتیک (داده‌ها حفظ می‌شوند)"
    rm -rf "$VENV_DIR" "$PROJECT_DIR/staticfiles"
fi

echo "[ok] حذف نصب انجام شد."
echo "یادآوری: db.sqlite3، media/ و .env حذف نشده‌اند."
