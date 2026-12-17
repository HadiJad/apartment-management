#!/usr/bin/env bash
# ============================================================
# Apartment Management - safe updater
# ------------------------------------------------------------
# Pulls the latest code from GitHub and applies the update
# without touching user data:
#   - db.sqlite3, media/ and .env are backed up first
#   - code is updated with git (local tracked changes are stashed)
#   - dependencies are installed (offline wheels first)
#   - migrations and collectstatic are run
#   - the systemd service is restarted when installed
#   - on failure the previous code and database are restored
#
# Usage:
#   bash update.sh                  # safe update from origin/main
#   sudo bash update.sh             # same, with root access for systemd
#   bash update.sh --online         # allow PyPI fallback if wheels fail
#   bash update.sh --branch main    # update from a specific branch
#   bash update.sh --no-restart     # update files only (do not touch service)
#   bash update.sh --no-backup      # skip database/media backup (not advised)
#
# Tunable environment variables:
#   REMOTE=origin BRANCH=main VENV_DIR=... SERVICE_NAME=... BACKUP_DIR=...
# ============================================================

set -Eeuo pipefail

# Re-execute a copy of this script so git updating update.sh itself cannot
# interrupt the currently running shell script.
if [ "${APARTMENT_UPDATE_RELOCATED:-0}" != "1" ]; then
    TMP_UPDATE_SCRIPT="$(mktemp "${TMPDIR:-/tmp}/apartment-update.XXXXXX.sh")"
    cp "${BASH_SOURCE[0]}" "$TMP_UPDATE_SCRIPT"
    chmod +x "$TMP_UPDATE_SCRIPT"
    export APARTMENT_UPDATE_RELOCATED=1
    export APARTMENT_UPDATE_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    export APARTMENT_UPDATE_TMP_SCRIPT="$TMP_UPDATE_SCRIPT"
    exec bash "$TMP_UPDATE_SCRIPT" "$@"
fi

SCRIPT_DIR="${APARTMENT_UPDATE_SCRIPT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
TMP_UPDATE_SCRIPT="${APARTMENT_UPDATE_TMP_SCRIPT:-}"
if [ -n "$TMP_UPDATE_SCRIPT" ]; then
    trap 'rm -f "$TMP_UPDATE_SCRIPT"' EXIT
fi

if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/Project_apartment_management/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
else
    printf '\n\033[1;31m[x] Project directory (manage.py) not found: %s\033[0m\n' "$SCRIPT_DIR" >&2
    exit 1
fi

REMOTE="${REMOTE:-origin}"
BRANCH="${BRANCH:-main}"
VENV_DIR="${VENV_DIR:-$SCRIPT_DIR/venv}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_DIR/backups}"
SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"
REQUIREMENTS="$PROJECT_DIR/requirements.txt"
WHEELS_DIR="$PROJECT_DIR/wheels"
RUN_USER="${RUN_USER:-${SUDO_USER:-$(id -un)}}"
RUN_GROUP="${RUN_GROUP:-$(id -gn "$RUN_USER" 2>/dev/null || id -gn)}"

ALLOW_ONLINE=0
DO_BACKUP=1
DO_RESTART=1

say()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  {
    printf '\n\033[1;31m[x] %s\033[0m\n' "$*" >&2
    if [ "${ROLLBACK_NEEDED:-0}" -eq 1 ]; then
        rollback_and_exit 1
    fi
    exit 1
}

usage() {
    cat <<'USAGE'
Apartment Management - safe updater

Usage:
  bash update.sh                  safe update from origin/main
  sudo bash update.sh             same, with root access for systemd
  bash update.sh --online         allow online PyPI fallback if wheels fail
  bash update.sh --offline        never use the network for pip (default)
  bash update.sh --branch NAME    update from another branch
  bash update.sh --no-restart     do not stop/restart the systemd service
  bash update.sh --no-backup      skip database/media backup (not advised)
  bash update.sh --help           show this help

Data safety:
  db.sqlite3, media/, and .env are ignored by git and never overwritten.
  They are backed up to backups/update-<timestamp>/ before updating.
  If migration/check fails, the previous code and database are restored.

Environment variables:
  REMOTE, BRANCH, VENV_DIR, BACKUP_DIR, SERVICE_NAME, RUN_USER
USAGE
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --online)     ALLOW_ONLINE=1 ;;
        --offline)    ALLOW_ONLINE=0 ;;
        --no-backup)  DO_BACKUP=0 ;;
        --no-restart) DO_RESTART=0 ;;
        --branch)
            [ "$#" -ge 2 ] || die "--branch needs a value"
            BRANCH="$2"
            shift
            ;;
        --branch=*)   BRANCH="${1#--branch=}" ;;
        -h|--help)    usage; exit 0 ;;
        *)            die "Unknown option: $1 (see --help)" ;;
    esac
    shift
done

[ -f "$PROJECT_DIR/manage.py" ] || die "manage.py not found in $PROJECT_DIR"
[ -f "$REQUIREMENTS" ] || die "requirements.txt not found: $REQUIREMENTS"

command -v git >/dev/null 2>&1 || die "git is required to update the project."
git -C "$PROJECT_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    || die "Not a git repository: $PROJECT_DIR"

git_cmd() {
    git -C "$PROJECT_DIR" -c safe.directory="$PROJECT_DIR" "$@"
}

if [ "$(id -u)" -eq 0 ]; then SUDO=""; else SUDO="sudo"; fi

service_installed() {
    command -v systemctl >/dev/null 2>&1 \
        && systemctl list-unit-files 2>/dev/null | grep -q "^${SERVICE_NAME}"
}

start_service() {
    if service_installed; then
        $SUDO systemctl start "$SERVICE_NAME" || true
    fi
}

say "Project directory: $PROJECT_DIR"
say "Fetching $BRANCH from $REMOTE"
git_cmd fetch --prune "$REMOTE" "$BRANCH" \
    || die "Could not fetch from GitHub. Check your network connection and git remote."

TARGET_COMMIT="$(git_cmd rev-parse "$REMOTE/$BRANCH")"
CURRENT_COMMIT="$(git_cmd rev-parse HEAD 2>/dev/null || true)"

if [ "$CURRENT_COMMIT" = "$TARGET_COMMIT" ]; then
    say "Already up to date: $(git_cmd rev-parse --short HEAD) ($BRANCH)."
    exit 0
fi

say "Update available:"
printf '    Current: %s\n    Latest : %s\n' \
    "$(git_cmd rev-parse --short HEAD 2>/dev/null || echo unknown)" \
    "$(git_cmd rev-parse --short "$TARGET_COMMIT")"

SERVICE_STOPPED=0
BACKUP_PATH=""
ROLLBACK_NEEDED=0
STASHED=0

rollback_and_exit() {
    local status="${1:-$?}"
    trap - ERR
    if [ "$ROLLBACK_NEEDED" -eq 1 ]; then
        warn "Update failed; restoring the previous version..."
        if [ -n "$CURRENT_COMMIT" ]; then
            git_cmd reset --hard "$CURRENT_COMMIT" >/dev/null 2>&1 || true
        fi
        if [ -n "$BACKUP_PATH" ] && [ -f "$BACKUP_PATH/db.sqlite3" ]; then
            rm -f "$PROJECT_DIR/db.sqlite3-wal" "$PROJECT_DIR/db.sqlite3-shm" 2>/dev/null || true
            cp -p "$BACKUP_PATH/db.sqlite3" "$PROJECT_DIR/db.sqlite3" 2>/dev/null || true
        fi
        warn "Previous version restored. Backup kept at: ${BACKUP_PATH:-none}"
    fi
    if [ "$SERVICE_STOPPED" -eq 1 ]; then
        start_service
    fi
    exit "$status"
}
trap rollback_and_exit ERR

# ------------------------------------------------------------
# 1) Stop service (if managed by systemd) before consistent backup
# ------------------------------------------------------------
if [ "$DO_RESTART" -eq 1 ] && service_installed; then
    say "Stopping service $SERVICE_NAME"
    $SUDO systemctl stop "$SERVICE_NAME" || true
    SERVICE_STOPPED=1
fi

# ------------------------------------------------------------
# 2) Backup database, media and .env
# ------------------------------------------------------------
if [ "$DO_BACKUP" -eq 1 ]; then
    STAMP="$(date +%Y%m%d-%H%M%S)"
    BACKUP_PATH="$BACKUP_DIR/update-$STAMP"
    say "Backing up data to $BACKUP_PATH"
    umask 077
    mkdir -p "$BACKUP_PATH"
    chmod 700 "$BACKUP_DIR" "$BACKUP_PATH" 2>/dev/null || true

    if [ -f "$PROJECT_DIR/db.sqlite3" ]; then
        PY_BACKUP=""
        if [ -x "$VENV_DIR/bin/python" ]; then
            PY_BACKUP="$VENV_DIR/bin/python"
        elif command -v python3 >/dev/null 2>&1; then
            PY_BACKUP="python3"
        fi
        if [ -n "$PY_BACKUP" ]; then
            "$PY_BACKUP" - "$PROJECT_DIR/db.sqlite3" "$BACKUP_PATH/db.sqlite3" <<'PY'
import sqlite3
import sys

source_path, dest_path = sys.argv[1], sys.argv[2]
source = sqlite3.connect(source_path, timeout=30)
dest = sqlite3.connect(dest_path)
try:
    with dest:
        source.backup(dest)
finally:
    dest.close()
    source.close()
PY
        else
            cp -p "$PROJECT_DIR/db.sqlite3" "$BACKUP_PATH/db.sqlite3"
        fi
    fi

    if [ -f "$PROJECT_DIR/.env" ]; then
        cp -p "$PROJECT_DIR/.env" "$BACKUP_PATH/.env"
    fi

    if [ -d "$PROJECT_DIR/media" ]; then
        tar -czf "$BACKUP_PATH/media.tar.gz" -C "$PROJECT_DIR" media
    fi

    {
        echo "previous_commit=$CURRENT_COMMIT"
        echo "target_commit=$TARGET_COMMIT"
        echo "branch=$BRANCH"
        echo "updated_at=$(date -Iseconds 2>/dev/null || date)"
    } > "$BACKUP_PATH/info.txt"
    chmod 600 "$BACKUP_PATH"/* 2>/dev/null || true
    umask 022
    say "Backup complete."
else
    warn "Skipping backup (--no-backup). Data files are still ignored by git."
fi

# ------------------------------------------------------------
# 3) Save local tracked changes and update code
# ------------------------------------------------------------
if [ -n "$(git_cmd status --porcelain --untracked-files=no)" ]; then
    STASH_MSG="pre-update-$(date +%Y%m%d-%H%M%S)"
    say "Saving local tracked changes with git stash ($STASH_MSG)"
    git_cmd stash push -m "$STASH_MSG" >/dev/null
    STASHED=1
fi

# Safety: tracked data files must never be overwritten or deleted by an update.
# (They are in .gitignore; this is an extra defensive check before touching code.)
for data_path in db.sqlite3 .env; do
    if git_cmd ls-files --error-unmatch "$data_path" >/dev/null 2>&1 \
        || git_cmd cat-file -e "$TARGET_COMMIT:$data_path" 2>/dev/null; then
        die "Refusing to update: $data_path is tracked in git. Remove it from git first."
    fi
done

ROLLBACK_NEEDED=1
say "Updating project code to $REMOTE/$BRANCH"
git_cmd checkout -B "$BRANCH" "$TARGET_COMMIT" >/dev/null

# ------------------------------------------------------------
# 4) Install/update dependencies
# ------------------------------------------------------------
[ -x "$VENV_DIR/bin/python" ] \
    || die "Virtual environment not found at $VENV_DIR. Run install.sh first."

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python -m pip --version >/dev/null 2>&1 || python -m ensurepip --upgrade >/dev/null 2>&1 || true

installed=0
if [ -d "$WHEELS_DIR" ] && compgen -G "$WHEELS_DIR/*.whl" >/dev/null; then
    say "Installing dependencies offline from wheels/"
    if python -m pip install --disable-pip-version-check --no-index \
        --find-links "$WHEELS_DIR" -r "$REQUIREMENTS"; then
        installed=1
    else
        warn "Offline dependency install did not complete."
    fi
else
    warn "wheels/ directory is missing or empty."
fi

if [ "$installed" -eq 0 ]; then
    if [ "$ALLOW_ONLINE" -eq 1 ]; then
        say "Installing dependencies online from PyPI"
        python -m pip install --disable-pip-version-check -r "$REQUIREMENTS"
    else
        die "Offline dependency install failed. Re-run with --online to allow PyPI."
    fi
fi

python -c 'import django' >/dev/null 2>&1 || die "Django is not available."

# ------------------------------------------------------------
# 5) Apply database migrations and refresh static files
# ------------------------------------------------------------
say "Running database migrations"
python "$PROJECT_DIR/manage.py" migrate --noinput

say "Collecting static files"
python "$PROJECT_DIR/manage.py" collectstatic --noinput

say "Running project health check"
python "$PROJECT_DIR/manage.py" check

if [ "$(id -u)" -eq 0 ] && [ "$RUN_USER" != "root" ]; then
    say "Setting runtime file ownership to $RUN_USER"
    chown -R "$RUN_USER:$RUN_GROUP" "$VENV_DIR" 2>/dev/null || true
    for path in "$PROJECT_DIR/db.sqlite3" "$PROJECT_DIR/.env" "$PROJECT_DIR/staticfiles" "$PROJECT_DIR/media" "$PROJECT_DIR/backups"; do
        if [ -e "$path" ]; then
            chown -R "$RUN_USER:$RUN_GROUP" "$path" 2>/dev/null || true
        fi
    done
fi

# ------------------------------------------------------------
# 6) Restart service (still rollback-able until it is healthy)
# ------------------------------------------------------------
if [ "$DO_RESTART" -eq 1 ] && service_installed; then
    say "Starting service $SERVICE_NAME"
    $SUDO systemctl daemon-reload
    $SUDO systemctl start "$SERVICE_NAME"
    sleep 2
    if ! $SUDO systemctl is-active --quiet "$SERVICE_NAME"; then
        die "Service $SERVICE_NAME failed to start after update."
    fi
    $SUDO systemctl --no-pager --full status "$SERVICE_NAME" | head -20 || true
elif [ "$DO_RESTART" -eq 1 ]; then
    warn "systemd service $SERVICE_NAME is not installed; skipping restart."
fi

ROLLBACK_NEEDED=0

printf '\n\033[1;32mUpdate complete.\033[0m\n'
printf '    Version : %s\n' "$(git_cmd rev-parse --short HEAD)"
printf '    Branch  : %s\n' "$BRANCH"
if [ -n "$BACKUP_PATH" ]; then
    printf '    Backup  : %s\n' "$BACKUP_PATH"
fi
if [ "$STASHED" -eq 1 ]; then
    printf '    Local changes were saved in git stash (use "git stash list" to view).\n'
fi
cat <<'DONE'
    Data (db.sqlite3, media/, .env) was preserved.
DONE
