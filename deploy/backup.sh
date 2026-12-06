#!/usr/bin/env bash
#
# Create an encrypted-ready backup of the database, uploads and settings.
# The archive contains client data - keep it private (mode 600).
#
# Usage: sudo bash deploy/backup.sh [output-directory]
#
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/apartment-management}"
APP_USER="${APP_USER:-apartment}"
BACKUP_DIR="${1:-${BACKUP_DIR:-/var/backups/apartment-management}}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

log() { printf '[backup] %s\n' "$*"; }
die() { printf '[backup] ERROR: %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Run as root."
[[ -f "$APP_DIR/app/db.sqlite3" ]] || die "Database not found: $APP_DIR/app/db.sqlite3"
id "$APP_USER" >/dev/null 2>&1 || die "User not found: $APP_USER"

STAMP="$(date +%Y%m%d-%H%M%S)"
TMP_DIR="$(mktemp -d)"
ARCHIVE="$BACKUP_DIR/apartment-${STAMP}.tar.gz"

cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

log "Creating consistent SQLite snapshot..."
runuser -u "$APP_USER" -- sqlite3 "$APP_DIR/app/db.sqlite3" \
    ".backup '$TMP_DIR/db.sqlite3'"
chmod 600 "$TMP_DIR/db.sqlite3"

log "Packing database, media and .env..."
tar -czf "$ARCHIVE" \
    -C "$TMP_DIR" db.sqlite3 \
    -C "$APP_DIR/app" media .env 2>/dev/null

chmod 600 "$ARCHIVE"
chown root:root "$ARCHIVE"

log "Removing archives older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -maxdepth 1 -name 'apartment-*.tar.gz' \
    -type f -mtime "+${RETENTION_DAYS}" -delete

log "Backup written: $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"
log "WARNING: this archive contains personal data. Encrypt it before copying"
log "         it to another server, e.g. openssl enc -aes-256-cbc -pbkdf2 -in $ARCHIVE -out $ARCHIVE.enc"
