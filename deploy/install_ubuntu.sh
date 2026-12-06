#!/usr/bin/env bash
#
# One-command installer for Apartment Management on Ubuntu 24.04 LTS.
#
# Usage (recommended):
#   curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
#   sudo bash install.sh
#
# Or from a clone:
#   sudo bash deploy/install_ubuntu.sh
#
# Non-interactive example:
#   sudo DOMAIN=example.com ADMIN_EMAIL=me@example.com \
#        ADMIN_PASSWORD='StrongPass123!' BUILDING_NAME='My Building' \
#        bash deploy/install_ubuntu.sh
#
# Optional environment variables:
#   DOMAIN, ADMIN_USERNAME, ADMIN_EMAIL, ADMIN_PASSWORD,
#   BUILDING_NAME, BUILDING_CARD_NUMBER, BUILDING_CARD_OWNER,
#   APP_DIR (/opt/apartment-management), APP_USER (apartment),
#   PORT (8000), REPO_URL, BRANCH (main), ENABLE_UFW (1),
#   RECONFIGURE (0), USE_LOCAL_SOURCE (0), SKIP_APT (0)
#
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/HadiJad/apartment-management.git}"
BRANCH="${BRANCH:-main}"
APP_DIR="${APP_DIR:-/opt/apartment-management}"
APP_USER="${APP_USER:-apartment}"
PORT="${PORT:-8000}"
ENABLE_UFW="${ENABLE_UFW:-1}"
RECONFIGURE="${RECONFIGURE:-0}"
USE_LOCAL_SOURCE="${USE_LOCAL_SOURCE:-0}"
SKIP_APT="${SKIP_APT:-0}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

log()  { printf '\033[1;32m[apartment]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[apartment]\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m[apartment]\033[0m %s\n' "$*" >&2; exit 1; }

if [[ "${EUID}" -ne 0 ]]; then
    die "Run this script as root: sudo bash $0"
fi

if [[ -f /etc/os-release ]]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    if [[ "${ID:-}" != "ubuntu" ]]; then
        warn "This installer is tested on Ubuntu 24.04. Detected: ${PRETTY_NAME:-unknown}."
    fi
else
    warn "Cannot detect the operating system. Continuing anyway."
fi

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ask() {
    # ask <variable-name> <prompt> <default>
    local __var="$1" __prompt="$2" __default="${3:-}" __answer=""
    if [[ -n "${!__var:-}" ]]; then
        return 0
    fi
    if [[ -r /dev/tty ]]; then
        read -r -p "${__prompt}${__default:+ [$__default]}: " __answer < /dev/tty || true
    fi
    if [[ -z "$__answer" ]]; then
        __answer="$__default"
    fi
    printf -v "$__var" '%s' "$__answer"
}

generate_password() {
    python3 - <<'PY'
import secrets
import string
alphabet = string.ascii_letters + string.digits + "!@#%+-_"
print("".join(secrets.choice(alphabet) for _ in range(20)))
PY
}

# ---------------------------------------------------------------------------
# 1. System packages
# ---------------------------------------------------------------------------

if [[ "$SKIP_APT" != "1" ]]; then
    log "Installing system packages..."
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y
    apt-get install -y \
        python3 python3-venv python3-pip \
        git nginx sqlite3 curl ufw openssl rsync ca-certificates
else
    log "SKIP_APT=1 - skipping apt-get."
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    die "Python 3.12+ is required. Ubuntu 24.04 LTS provides Python 3.12."
fi

# ---------------------------------------------------------------------------
# 2. Service user and source code
# ---------------------------------------------------------------------------

if ! id "$APP_USER" >/dev/null 2>&1; then
    log "Creating system user: $APP_USER"
    useradd --system --create-home --home-dir "/home/$APP_USER" \
        --shell /usr/sbin/nologin "$APP_USER"
fi

mkdir -p "$APP_DIR"
chmod 755 "$APP_DIR"

if [[ "$USE_LOCAL_SOURCE" == "1" ]]; then
    SOURCE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
    [[ -f "$SOURCE_DIR/manage.py" ]] || die "USE_LOCAL_SOURCE=1 but no manage.py in $SOURCE_DIR"
    log "Copying source from $SOURCE_DIR ..."
    mkdir -p "$APP_DIR/app"
    rsync -a --delete \
        --exclude '.git' --exclude '.env' --exclude 'db.sqlite3' \
        --exclude 'db.sqbpro' --exclude 'media/' --exclude 'staticfiles/' \
        --exclude '__pycache__' \
        "$SOURCE_DIR"/ "$APP_DIR/app"/
elif [[ -d "$APP_DIR/app/.git" ]]; then
    log "Updating source code..."
    runuser -u "$APP_USER" -- git -C "$APP_DIR/app" fetch --depth 1 origin "$BRANCH"
    runuser -u "$APP_USER" -- git -C "$APP_DIR/app" reset --hard "origin/$BRANCH"
else
    log "Cloning $REPO_URL ($BRANCH)..."
    rm -rf "$APP_DIR/app"
    git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$APP_DIR/app"
fi

chown -R "$APP_USER:$APP_USER" "$APP_DIR"
mkdir -p "$APP_DIR/app/media"
chmod 750 "$APP_DIR/app/media"
chown "$APP_USER:$APP_USER" "$APP_DIR/app/media"

# ---------------------------------------------------------------------------
# 3. Python environment
# ---------------------------------------------------------------------------

if [[ ! -x "$APP_DIR/venv/bin/python" ]]; then
    log "Creating virtual environment..."
    python3 -m venv "$APP_DIR/venv"
    chown -R "$APP_USER:$APP_USER" "$APP_DIR/venv"
fi

log "Installing Python dependencies..."
runuser -u "$APP_USER" -- "$APP_DIR/venv/bin/pip" install --upgrade pip wheel >/dev/null
runuser -u "$APP_USER" -- "$APP_DIR/venv/bin/pip" install -r "$APP_DIR/app/requirements.txt"

# ---------------------------------------------------------------------------
# 4. Configuration (.env)
# ---------------------------------------------------------------------------

SERVER_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
SERVER_IP="${SERVER_IP:-127.0.0.1}"

if [[ -f "$APP_DIR/app/.env" && "$RECONFIGURE" != "1" ]]; then
    log "Existing .env kept. Set RECONFIGURE=1 to regenerate it."
    DOMAIN="${DOMAIN:-$(grep -E '^DJANGO_ALLOWED_HOSTS=' "$APP_DIR/app/.env" | cut -d= -f2 | cut -d, -f1 || true)}"
else
    ask DOMAIN "Domain name (empty = access by server IP ${SERVER_IP})" ""
    ask ADMIN_USERNAME "Admin username" "admin"
    ask ADMIN_EMAIL "Admin email" "admin@${DOMAIN:-$SERVER_IP}"
    if [[ -z "${ADMIN_PASSWORD:-}" ]]; then
        ADMIN_PASSWORD="$(generate_password)"
        ADMIN_PASSWORD_GENERATED=1
    fi
    ask BUILDING_NAME "Building name" "ساختمان من"
    ask BUILDING_CARD_NUMBER "Building fund card number (optional)" ""
    ask BUILDING_CARD_OWNER "Card owner name (optional)" ""

    SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"

    if [[ -n "$DOMAIN" ]]; then
        ALLOWED_HOSTS="${DOMAIN},www.${DOMAIN},localhost,127.0.0.1,${SERVER_IP}"
        CSRF_ORIGINS="https://${DOMAIN},https://www.${DOMAIN}"
    else
        ALLOWED_HOSTS="localhost,127.0.0.1,${SERVER_IP}"
        CSRF_ORIGINS="http://${SERVER_IP}"
    fi

    log "Writing $APP_DIR/app/.env"
    cat > "$APP_DIR/app/.env" <<EOF
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=${ALLOWED_HOSTS}
DJANGO_CSRF_TRUSTED_ORIGINS=${CSRF_ORIGINS}
BUILDING_NAME=${BUILDING_NAME}
BUILDING_CARD_NUMBER=${BUILDING_CARD_NUMBER}
BUILDING_CARD_OWNER=${BUILDING_CARD_OWNER}
DJANGO_SESSION_COOKIE_AGE=900
DJANGO_LANGUAGE_CODE=fa-ir
DJANGO_TIME_ZONE=Asia/Tehran
DJANGO_SECURE_SSL_REDIRECT=False
DJANGO_SESSION_COOKIE_SECURE=False
DJANGO_CSRF_COOKIE_SECURE=False
DJANGO_SECURE_HSTS_SECONDS=0
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=False
DJANGO_SECURE_HSTS_PRELOAD=False
DJANGO_LOG_LEVEL=INFO
EOF
    chown "$APP_USER:$APP_USER" "$APP_DIR/app/.env"
    chmod 600 "$APP_DIR/app/.env"
fi

# ---------------------------------------------------------------------------
# 5. Database, static files, admin account
# ---------------------------------------------------------------------------
cd "$APP_DIR/app"

log "Applying database migrations..."
runuser -u "$APP_USER" -- "$APP_DIR/venv/bin/python" manage.py migrate --noinput

log "Collecting static files..."
runuser -u "$APP_USER" -- "$APP_DIR/venv/bin/python" manage.py collectstatic --noinput --clear

if [[ -n "${ADMIN_USERNAME:-}" && -n "${ADMIN_PASSWORD:-}" ]]; then
    log "Creating admin account '$ADMIN_USERNAME' (if it does not exist)..."
    DJANGO_SUPERUSER_PASSWORD="$ADMIN_PASSWORD" \
        runuser -u "$APP_USER" -- env DJANGO_SUPERUSER_PASSWORD="$ADMIN_PASSWORD" \
        "$APP_DIR/venv/bin/python" manage.py createsuperuser \
        --noinput --username "$ADMIN_USERNAME" --email "$ADMIN_EMAIL" \
        >/dev/null 2>&1 || warn "Admin user already exists - password was not changed."
fi

# Restrict database permissions.
if [[ -f "$APP_DIR/app/db.sqlite3" ]]; then
    chown "$APP_USER:$APP_USER" "$APP_DIR/app/db.sqlite3"
    chmod 600 "$APP_DIR/app/db.sqlite3"
fi

# ---------------------------------------------------------------------------
# 6. systemd service
# ---------------------------------------------------------------------------

log "Installing systemd service..."
sed -e "s|__APP_USER__|${APP_USER}|g" \
    -e "s|__APP_DIR__|${APP_DIR}|g" \
    -e "s|__PORT__|${PORT}|g" \
    "$APP_DIR/app/deploy/apartment.service.template" \
    > /etc/systemd/system/apartment.service
chmod 644 /etc/systemd/system/apartment.service

systemctl daemon-reload
systemctl enable apartment.service >/dev/null
systemctl restart apartment.service

# ---------------------------------------------------------------------------
# 7. Nginx
# ---------------------------------------------------------------------------

if [[ -n "${DOMAIN:-}" ]]; then
    SERVER_NAME="$DOMAIN www.$DOMAIN"
else
    SERVER_NAME="_"
fi

log "Configuring Nginx..."
sed -e "s|__DOMAIN__|${SERVER_NAME}|g" \
    -e "s|__APP_DIR__|${APP_DIR}|g" \
    -e "s|__PORT__|${PORT}|g" \
    "$APP_DIR/app/deploy/nginx.conf.template" \
    > /etc/nginx/sites-available/apartment-management

ln -sfn /etc/nginx/sites-available/apartment-management \
    /etc/nginx/sites-enabled/apartment-management
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

# ---------------------------------------------------------------------------
# 8. Firewall
# ---------------------------------------------------------------------------

if [[ "$ENABLE_UFW" == "1" ]] && command -v ufw >/dev/null 2>&1; then
    log "Configuring UFW (SSH + Nginx)..."
    ufw allow OpenSSH >/dev/null 2>&1 || true
    ufw allow 'Nginx Full' >/dev/null 2>&1 || true
    ufw --force enable >/dev/null 2>&1 || warn "Could not enable UFW automatically."
fi

# ---------------------------------------------------------------------------
# 9. HTTPS with Let's Encrypt (optional but recommended)
# ---------------------------------------------------------------------------

if [[ -n "${DOMAIN:-}" ]]; then
    if [[ -z "${ADMIN_EMAIL:-}" ]]; then
        warn "ADMIN_EMAIL is empty - skipping automatic HTTPS."
    else
        log "Requesting Let's Encrypt certificate for ${DOMAIN}..."
        if apt-get install -y certbot python3-certbot-nginx >/dev/null 2>&1 \
            && certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos \
                --redirect -m "$ADMIN_EMAIL" >/dev/null 2>&1; then
            log "HTTPS enabled. Turning on secure cookies and HSTS..."
            sed -i \
                -e 's|^DJANGO_SESSION_COOKIE_SECURE=.*|DJANGO_SESSION_COOKIE_SECURE=True|' \
                -e 's|^DJANGO_CSRF_COOKIE_SECURE=.*|DJANGO_CSRF_COOKIE_SECURE=True|' \
                -e 's|^DJANGO_SECURE_HSTS_SECONDS=.*|DJANGO_SECURE_HSTS_SECONDS=31536000|' \
                -e 's|^DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=.*|DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=True|' \
                "$APP_DIR/app/.env"
            systemctl restart apartment.service
            nginx -t && systemctl reload nginx
        else
            warn "Automatic HTTPS failed. Make sure ${DOMAIN} points to this server,"
            warn "then run: sudo certbot --nginx -d ${DOMAIN}"
        fi
    fi
else
    warn "No domain configured: the site is reachable over plain HTTP."
    warn "For production use a domain and HTTPS (re-run with RECONFIGURE=1)."
fi

# ---------------------------------------------------------------------------
# 10. Summary
# ---------------------------------------------------------------------------

sleep 2
if ! systemctl is-active --quiet apartment.service; then
    warn "The service is not running. Inspect logs with:"
    warn "  journalctl -u apartment.service -n 100 --no-pager"
fi

echo
log "Installation finished."
if [[ -n "${DOMAIN:-}" ]]; then
    log "URL:   https://${DOMAIN}/"
    log "Admin: https://${DOMAIN}/admin/"
else
    log "URL:   http://${SERVER_IP}/"
    log "Admin: http://${SERVER_IP}/admin/"
fi
log "App directory: $APP_DIR/app"
log "Service:       systemctl status apartment"
log "Logs:          journalctl -u apartment -f"

if [[ "${ADMIN_PASSWORD_GENERATED:-0}" == "1" ]]; then
    echo
    warn "SAVE THIS PASSWORD NOW - it will not be shown again:"
    warn "  username: ${ADMIN_USERNAME}"
    warn "  password: ${ADMIN_PASSWORD}"
fi

if [[ "${RECONFIGURE:-0}" != "1" && -f "$APP_DIR/app/.env" ]]; then
    log "To change settings later: sudo nano $APP_DIR/app/.env && sudo systemctl restart apartment"
fi
