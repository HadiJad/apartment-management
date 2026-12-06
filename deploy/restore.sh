#!/usr/bin/env bash
#
# Restore a backup created by deploy/backup.sh.
#
# Usage: sudo bash deploy/restore.sh /var/backups/apartment-management/apartment-YYYYmmdd-HHMMSS.tar.gz
#
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/apartment-management}"
APP_USER="${APP_USER:-apartment}"
ARCHIVE="${1:-}"

log() { printf '[restore] %s\n' "$*"; }
die() { printf '[restore] ERROR: %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Run as root."
[[ -n "$ARCHIVE" && -f "$ARCHIVE" ]] || die "Usage: $0 /path/to/apartment-*.tar.gz"
[[ -f "$APP_DIR/app/manage.py" ]] || die "Application not found in $APP_DIR/app"

TMP_DIR="$(mktemp -d)"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

log "Extracting archive..."
tar -xzf "$ARCHIVE" -C "$TMP_DIR"
[[ -f "$TMP_DIR/db.sqlite3" ]] || die "Archive does not contain db.sqlite3"

STAMP="$(date +%Y%m%d-%H%M%S)"
ROLLBACK="$APP_DIR/rollback-$STAMP"
mkdir -p "$ROLLBACK"

log "Stopping service..."
systemctl stop apartment.service || true

log "Saving current state to $ROLLBACK ..."
[[ -f "$APP_DIR/app/db.sqlite3" ]] && cp -a "$APP_DIR/app/db.sqlite3" "$ROLLBACK/"
[[ -d "$APP_DIR/app/media" ]] && cp -a "$APP_DIR/app/media" "$ROLLBACK/media"
[[ -f "$APP_DIR/app/.env" ]] && cp -a "$APP_DIR/app/.env" "$ROLLBACK/.env"

log "Restoring files..."
install -o "$APP_USER" -g "$APP_USER" -m 600 "$TMP_DIR/db.sqlite3" "$APP_DIR/app/db.sqlite3"

if [[ -d "$TMP_DIR/media" ]]; then
    rm -rf "$APP_DIR/app/media"
    cp -a "$TMP_DIR/media" "$APP_DIR/app/media"
fi

if [[ -f "$TMP_DIR/.env" ]]; then
    install -o "$APP_USER" -g "$APP_USER" -m 600 "$TMP_DIR/.env" "$APP_DIR/app/.env"
fi

chown -R "$APP_USER:$APP_USER" "$APP_DIR/app/media"
chmod 750 "$APP_DIR/app/media"

log "Applying migrations..."
cd "$APP_DIR/app"
runuser -u "$APP_USER" -- "$APP_DIR/venv/bin/python" manage.py migrate --noinput

log "Starting service..."
systemctl start apartment.service
sleep 2
systemctl is-active --quiet apartment.service \
    && log "Restore complete." \
    || die "Service failed to start. Check: journalctl -u apartment -n 100"
