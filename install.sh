#!/usr/bin/env bash
# ============================================================
# نصب کامل و آفلاین سامانه مدیریت ساختمان
# ------------------------------------------------------------
# این اسکریپت:
#   1) محیط مجازی Python می‌سازد
#   2) بسته‌ها را به‌صورت آفلاین از پوشه wheels نصب می‌کند
#   3) دیتابیس را migrate می‌کند
#   4) فایل‌های استاتیک را جمع‌آوری می‌کند
#   5) سرویس systemd با نام django_apratment.service می‌سازد
#   6) سرویس را برای اجرا در بوت فعال و اجرا می‌کند
#
# اجرا:
#   bash install.sh
#   یا
#   sudo bash install.sh
# ============================================================

set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

SERVICE_NAME="django_apratment.service"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
VENV_DIR="${VENV_DIR:-$APP_DIR/venv}"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
GUNICORN_BIND="${GUNICORN_BIND:-0.0.0.0:8000}"
RUN_USER="${RUN_USER:-${SUDO_USER:-$(id -un)}}"
RUN_GROUP="${RUN_GROUP:-$(id -gn "$RUN_USER" 2>/dev/null || id -gn)}"

say()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  { printf '\n\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }

if [ "$(id -u)" -eq 0 ]; then
    SUDO=""
else
    command -v sudo >/dev/null 2>&1 || die "برای ساخت سرویس به sudo نیاز است."
    SUDO="sudo"
fi

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    warn "$PYTHON_BIN پیدا نشد؛ از python3 استفاده می‌شود."
    PYTHON_BIN="python3"
fi
command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "Python نصب نیست."

say "پوشه پروژه: $APP_DIR"
say "کاربر اجرای سرویس: $RUN_USER"

# ------------------------------------------------------------
# 1) محیط مجازی
# ------------------------------------------------------------
if [ ! -x "$VENV_DIR/bin/python" ]; then
    say "ساخت محیط مجازی در $VENV_DIR"
    "$PYTHON_BIN" -m venv "$VENV_DIR"
else
    say "محیط مجازی از قبل موجود است."
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python -m pip install --quiet --upgrade pip || true

# ------------------------------------------------------------
# 2) نصب آفلاین بسته‌ها
# ------------------------------------------------------------
if [ -d "$APP_DIR/wheels" ] && [ -n "$(ls -A "$APP_DIR/wheels" 2>/dev/null || true)" ]; then
    say "نصب آفلاین بسته‌ها از پوشه wheels"
    pip install --no-index --find-links "$APP_DIR/wheels" -r requirements.txt
else
    warn "پوشه wheels خالی یا موجود نیست؛ تلاش برای نصب آنلاین."
    pip install -r requirements.txt
fi

# ------------------------------------------------------------
# 3) فایل تنظیمات محیطی و کلید امنیتی
# ------------------------------------------------------------
if [ ! -f "$APP_DIR/.env" ]; then
    say "ساخت فایل .env با کلید امنیتی تصادفی"
    SECRET_KEY="$(python - <<'PY'
import secrets
print(secrets.token_urlsafe(50))
PY
)"
    cat > "$APP_DIR/.env" <<ENVEOF
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,193.151.151.247
DJANGO_CSRF_TRUSTED_ORIGINS=http://193.151.151.247:8000,http://127.0.0.1:8000,http://localhost:8000
ENVEOF
    chmod 600 "$APP_DIR/.env"
else
    say "فایل .env از قبل موجود است (دست‌نخورده می‌ماند)."
fi

# ------------------------------------------------------------
# 4) migrate و collectstatic
# ------------------------------------------------------------
say "اجرای مهاجرت‌های دیتابیس"
python manage.py migrate --noinput

say "جمع‌آوری فایل‌های استاتیک"
python manage.py collectstatic --noinput

say "بررسی سلامت پروژه"
python manage.py check

# ------------------------------------------------------------
# 5) ساخت سرویس systemd
# ------------------------------------------------------------
say "ساخت سرویس $SERVICE_NAME"
$SUDO tee "$SERVICE_PATH" >/dev/null <<UNITEOF
[Unit]
Description=Django Apartment Management
After=network.target

[Service]
Type=simple
User=${RUN_USER}
Group=${RUN_GROUP}
WorkingDirectory=${APP_DIR}
EnvironmentFile=-${APP_DIR}/.env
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

say "فعال‌سازی و اجرای سرویس"
$SUDO systemctl daemon-reload
$SUDO systemctl enable "$SERVICE_NAME"
$SUDO systemctl restart "$SERVICE_NAME"

sleep 2
$SUDO systemctl --no-pager --full status "$SERVICE_NAME" || true

printf '\n\033[1;32mنصب کامل شد.\033[0m\n'
cat <<DONE
آدرس سرویس: http://<server-ip>:${GUNICORN_BIND##*:}
مدیریت سرویس:
  sudo systemctl status  ${SERVICE_NAME}
  sudo systemctl restart ${SERVICE_NAME}
  sudo journalctl -u ${SERVICE_NAME} -f

برای ساخت کاربر مدیر ارشد:
  source ${VENV_DIR}/bin/activate
  python manage.py createsuperuser
DONE
