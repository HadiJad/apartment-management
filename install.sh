#!/usr/bin/env bash
# ============================================================
# Apartment Management - installer
# ------------------------------------------------------------
# This script lives in the repository root (next to manage.py) and
# performs the full installation:
#   1) Create a Python virtual environment
#   2) Install dependencies offline from wheels/ (no network needed)
#   3) Generate .env with a random secret key
#   4) Run migrate and collectstatic
#   5) Create and start a systemd service (when systemd is available)
#
# After installation, update the project safely (keeping all data) with:
#   bash update.sh            # pulls latest code from GitHub
#
# Usage:
#   bash install.sh                 # full install + systemd service
#   sudo bash install.sh            # same, with root access
#   bash install.sh --no-service    # prepare only (no systemd)
#   bash install.sh --online        # allow online fallback if wheels fail
#   bash install.sh --offline       # never use the network (default)
#
# Tunable environment variables:
#   PYTHON_BIN=python3.12 VENV_DIR=/opt/venv GUNICORN_BIND=0.0.0.0:8000 \
#   GUNICORN_WORKERS=3 RUN_USER=www-data bash install.sh
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Support both layouts: scripts inside the project root, or one level above it.
if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/Project_apartment_management/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
else
    printf '\n\033[1;31m[x] Project directory (manage.py) not found: %s\033[0m\n' "$SCRIPT_DIR" >&2
    exit 1
fi

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
VENV_DIR="${VENV_DIR:-$SCRIPT_DIR/venv}"
PYTHON_BIN="${PYTHON_BIN:-}"
GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
GUNICORN_BIND="${GUNICORN_BIND:-0.0.0.0:8000}"
RUN_USER="${RUN_USER:-${SUDO_USER:-$(id -un)}}"
RUN_GROUP="${RUN_GROUP:-$(id -gn "$RUN_USER" 2>/dev/null || id -gn)}"
ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-asd+123}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@example.com}"
REQUIREMENTS="$PROJECT_DIR/requirements.txt"
WHEELS_DIR="$PROJECT_DIR/wheels"

INSTALL_SERVICE=1
ALLOW_ONLINE=0

say()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  { printf '\n\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }

usage() {
    cat <<'USAGE'
Apartment Management - installer

Usage:
  bash install.sh                 full install + systemd service
  sudo bash install.sh            same, with root access
  bash install.sh --no-service    prepare only (no systemd)
  bash install.sh --offline       never use the network (default)
  bash install.sh --online        allow online fallback if wheels fail
  bash install.sh --help          show this help

Environment variables:
  PYTHON_BIN, VENV_DIR, GUNICORN_BIND, GUNICORN_WORKERS, RUN_USER,
  SERVER_IP, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS,
  ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_EMAIL
USAGE
}

for arg in "$@"; do
    case "$arg" in
        --no-service) INSTALL_SERVICE=0 ;;
        --service)    INSTALL_SERVICE=1 ;;
        --offline)    ALLOW_ONLINE=0 ;;
        --online)     ALLOW_ONLINE=1 ;;
        -h|--help)    usage; exit 0 ;;
        *) die "Unknown option: $arg (see --help)" ;;
    esac
done

[ -f "$REQUIREMENTS" ] || die "requirements.txt not found: $REQUIREMENTS"

# ------------------------------------------------------------
# 0) Pick a compatible Python interpreter (Django 6 needs 3.12+)
# ------------------------------------------------------------
py_ok() {
    "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1
}

if [ -n "$PYTHON_BIN" ]; then
    command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "Python not found: $PYTHON_BIN"
    py_ok "$PYTHON_BIN" || die "$PYTHON_BIN is too old; Django 6 requires Python 3.12 or newer."
else
    for candidate in python3.12 python3.13 python3.11 python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 && py_ok "$candidate"; then
            PYTHON_BIN="$candidate"
            break
        fi
    done
fi

[ -n "$PYTHON_BIN" ] || die "Python 3.12 or newer was not found. Please install Python 3.12+."

say "Project directory: $PROJECT_DIR"
say "Python interpreter: $PYTHON_BIN ($("$PYTHON_BIN" -c 'import platform; print(platform.python_version())'))"
say "Virtual environment: $VENV_DIR"
say "Service user: $RUN_USER"

# ------------------------------------------------------------
# 1) Virtual environment
# ------------------------------------------------------------
if [ ! -x "$VENV_DIR/bin/python" ]; then
    say "Creating virtual environment in $VENV_DIR"
    "$PYTHON_BIN" -m venv "$VENV_DIR" || die "Failed to create the virtual environment. On Debian/Ubuntu install: sudo apt install python3-venv"
else
    say "Virtual environment already exists."
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

python -m pip --version >/dev/null 2>&1 || python -m ensurepip --upgrade >/dev/null 2>&1 || true

# ------------------------------------------------------------
# 2) Install dependencies offline from the bundled wheels
# ------------------------------------------------------------
installed=0

if [ -d "$WHEELS_DIR" ] && compgen -G "$WHEELS_DIR/*.whl" >/dev/null; then
    say "Installing dependencies offline from wheels/"
    if python -m pip install --disable-pip-version-check --no-index \
        --find-links "$WHEELS_DIR" -r "$REQUIREMENTS"; then
        installed=1
    else
        warn "Offline install did not complete (the wheels may not match this Python version or architecture)."
    fi
else
    warn "wheels/ directory is missing or empty."
fi

if [ "$installed" -eq 0 ]; then
    if [ "$ALLOW_ONLINE" -eq 1 ]; then
        say "Installing dependencies online from PyPI"
        python -m pip install --disable-pip-version-check -r "$REQUIREMENTS"
    else
        die "Offline install failed. Run with --online to allow a PyPI fallback."
    fi
fi

python -c 'import django' >/dev/null 2>&1 || die "Django was not installed."

# ------------------------------------------------------------
# 3) Environment file (.env)
# ------------------------------------------------------------
if [ ! -f "$PROJECT_DIR/.env" ]; then
    say "Creating .env with a random secret key"
    SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"

    # Override in advance with SERVER_IP=1.2.3.4 or DJANGO_ALLOWED_HOSTS=...
    ALLOWED_HOSTS_VALUE="${DJANGO_ALLOWED_HOSTS:-*}"
    CSRF_VALUE="${DJANGO_CSRF_TRUSTED_ORIGINS:-http://127.0.0.1:8000,http://localhost:8000}"
    if [ -n "${SERVER_IP:-}" ]; then
        CSRF_VALUE="${CSRF_VALUE},http://${SERVER_IP}:${GUNICORN_BIND##*:}"
    fi

    umask 077
    cat > "$PROJECT_DIR/.env" <<ENVEOF
# Apartment Management environment settings
# Edit these values to match your domain or IP address.
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_ALLOWED_HOSTS=${ALLOWED_HOSTS_VALUE}
DJANGO_CSRF_TRUSTED_ORIGINS=${CSRF_VALUE}
GEO_LANGUAGE_DETECTION=1
GEO_LANGUAGE_TRUST_X_FORWARDED_FOR=1
ENVEOF
    umask 022
    chmod 600 "$PROJECT_DIR/.env"
else
    say ".env already exists (left untouched)."
fi

mkdir -p "$PROJECT_DIR/media"

# ------------------------------------------------------------
# 4) migrate and collectstatic
# ------------------------------------------------------------
say "Running database migrations"
python "$PROJECT_DIR/manage.py" migrate --noinput

say "Collecting static files"
python "$PROJECT_DIR/manage.py" collectstatic --noinput

say "Running project health check"
python "$PROJECT_DIR/manage.py" check

# When installed via sudo, runtime files must belong to the service user.
if [ "$(id -u)" -eq 0 ] && [ "$RUN_USER" != "root" ]; then
    say "Setting runtime file ownership to $RUN_USER"
    chown -R "$RUN_USER:$RUN_GROUP" "$VENV_DIR" 2>/dev/null || true
    for path in "$PROJECT_DIR/db.sqlite3" "$PROJECT_DIR/.env" "$PROJECT_DIR/staticfiles" "$PROJECT_DIR/media"; do
        if [ -e "$path" ]; then
            chown -R "$RUN_USER:$RUN_GROUP" "$path" 2>/dev/null || true
        fi
    done
fi

# Create (or update) the default superuser. Override with ADMIN_USERNAME,
# ADMIN_PASSWORD and ADMIN_EMAIL environment variables.
say "Creating default admin user"
(cd "$PROJECT_DIR" && \
    ADMIN_USERNAME="$ADMIN_USERNAME" \
    ADMIN_PASSWORD="$ADMIN_PASSWORD" \
    ADMIN_EMAIL="$ADMIN_EMAIL" \
    python manage.py shell <<'PY'
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ["ADMIN_USERNAME"]
password = os.environ["ADMIN_PASSWORD"]
email = os.environ.get("ADMIN_EMAIL", "")

user, _ = User.objects.get_or_create(username=username)
if email:
    user.email = email
user.is_staff = True
user.is_superuser = True
user.set_password(password)
user.save()
PY
) || die "Failed to create the default admin user."

say "Admin user is ready."
printf '    Username: %s\n    Password: %s\n' "$ADMIN_USERNAME" "$ADMIN_PASSWORD"
printf '    Change this password after the first login.\n'

# ------------------------------------------------------------
# 5) systemd service
# ------------------------------------------------------------
if [ "$INSTALL_SERVICE" -eq 1 ]; then
    if ! command -v systemctl >/dev/null 2>&1 || [ ! -d /run/systemd/system ]; then
        warn "systemd is not available; skipping service creation. Use start.sh or gunicorn to run manually."
        INSTALL_SERVICE=0
    fi
fi

if [ "$INSTALL_SERVICE" -eq 1 ]; then
    if [ "$(id -u)" -eq 0 ]; then
        SUDO=""
    elif command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
    else
        die "sudo is required to create the service (or run with --no-service)."
    fi

    say "Creating service $SERVICE_NAME"
    $SUDO tee "$SERVICE_PATH" >/dev/null <<UNITEOF
[Unit]
Description=Django Apartment Management
After=network.target

[Service]
Type=simple
User=${RUN_USER}
Group=${RUN_GROUP}
WorkingDirectory=${PROJECT_DIR}
EnvironmentFile=-${PROJECT_DIR}/.env
Environment=PYTHONUNBUFFERED=1
ExecStart=${VENV_DIR}/bin/gunicorn \\
    --workers ${GUNICORN_WORKERS} \\
    --bind ${GUNICORN_BIND} \\
    --access-logfile - \\
    --error-logfile - \\
    Project_apartment_management.wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNITEOF

    say "Enabling and starting the service"
    $SUDO systemctl daemon-reload
    $SUDO systemctl enable "$SERVICE_NAME" >/dev/null 2>&1 || true
    $SUDO systemctl restart "$SERVICE_NAME"

    sleep 2
    $SUDO systemctl --no-pager --full status "$SERVICE_NAME" || true
fi

PORT="${GUNICORN_BIND##*:}"

printf '\n\033[1;32mInstallation complete.\033[0m\n'
cat <<DONE
Service URL: http://<server-ip>:${PORT}/
Service management:
  sudo systemctl status  ${SERVICE_NAME}
  sudo systemctl restart ${SERVICE_NAME}
  sudo journalctl -u ${SERVICE_NAME} -f

Safe update (latest code from GitHub, data preserved):
  cd "${PROJECT_DIR}"
  bash update.sh

Default admin login:
  Username: ${ADMIN_USERNAME}
  Password: ${ADMIN_PASSWORD}
  (change this password after the first login)

To change the admin password:
  cd "${PROJECT_DIR}"
  source "${VENV_DIR}/bin/activate"
  python manage.py changepassword ${ADMIN_USERNAME}

Manual run (without systemd):
  cd "${PROJECT_DIR}"
  source "${VENV_DIR}/bin/activate"
  gunicorn --workers ${GUNICORN_WORKERS} --bind ${GUNICORN_BIND} Project_apartment_management.wsgi:application
DONE
