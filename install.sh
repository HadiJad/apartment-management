#!/usr/bin/env bash
# ============================================================
# نصب سامانه مدیریت ساختمان
# ------------------------------------------------------------
# این اسکریپت در ریشه پروژه (کنار manage.py) قرار دارد و همه
# مراحل نصب را انجام می‌دهد:
#   1) ساخت محیط مجازی Python
#   2) نصب بسته‌ها (اول آفلاین از پوشه wheels، در صورت نیاز آنلاین)
#   3) ساخت فایل .env با کلید امنیتی تصادفی
#   4) migrate و collectstatic
#   5) ساخت و اجرای سرویس systemd (در صورت وجود systemd)
#
# اجرا:
#   bash install.sh                 # نصب کامل + سرویس systemd
#   sudo bash install.sh            # همان، با دسترسی root
#   bash install.sh --no-service    # فقط آماده‌سازی (بدون systemd)
#   bash install.sh --offline       # هرگز از اینترنت استفاده نکن
#   bash install.sh --online        # در صورت شکست نصب آفلاین، آنلاین نصب کن
#
# متغیرهای قابل تنظیم:
#   PYTHON_BIN=python3.12 VENV_DIR=/opt/venv GUNICORN_BIND=0.0.0.0:8000 \
#   GUNICORN_WORKERS=3 RUN_USER=www-data bash install.sh
# ============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# پشتیبانی از دو چیدمان: اسکریپت داخل ریشه پروژه، یا یک پوشه بالاتر
if [ -f "$SCRIPT_DIR/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/Project_apartment_management/manage.py" ]; then
    PROJECT_DIR="$SCRIPT_DIR/Project_apartment_management"
else
    printf '\n\033[1;31m[x] پوشه پروژه (manage.py) پیدا نشد: %s\033[0m\n' "$SCRIPT_DIR" >&2
    exit 1
fi

SERVICE_NAME="${SERVICE_NAME:-django_apratment.service}"
SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}"
VENV_DIR="${VENV_DIR:-$PROJECT_DIR/venv}"
PYTHON_BIN="${PYTHON_BIN:-}"
GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
GUNICORN_BIND="${GUNICORN_BIND:-0.0.0.0:8000}"
RUN_USER="${RUN_USER:-${SUDO_USER:-$(id -un)}}"
RUN_GROUP="${RUN_GROUP:-$(id -gn "$RUN_USER" 2>/dev/null || id -gn)}"
REQUIREMENTS="$PROJECT_DIR/requirements.txt"
WHEELS_DIR="$PROJECT_DIR/wheels"

INSTALL_SERVICE=1
ALLOW_ONLINE=1

say()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  { printf '\n\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }

usage() {
    sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'
}

for arg in "$@"; do
    case "$arg" in
        --no-service) INSTALL_SERVICE=0 ;;
        --service)    INSTALL_SERVICE=1 ;;
        --offline)    ALLOW_ONLINE=0 ;;
        --online)     ALLOW_ONLINE=1 ;;
        -h|--help)    usage; exit 0 ;;
        *) die "گزینه ناشناخته: $arg (برای راهنما: --help)" ;;
    esac
done

[ -f "$REQUIREMENTS" ] || die "فایل requirements.txt پیدا نشد: $REQUIREMENTS"

# ------------------------------------------------------------
# 0) انتخاب مفسر Python سازگار (Django 6 به Python 3.12+ نیاز دارد)
# ------------------------------------------------------------
py_ok() {
    "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1
}

if [ -n "$PYTHON_BIN" ]; then
    command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "Python پیدا نشد: $PYTHON_BIN"
    py_ok "$PYTHON_BIN" || die "$PYTHON_BIN قدیمی است؛ Django 6 به Python 3.12 یا بالاتر نیاز دارد."
else
    for candidate in python3.12 python3.13 python3.11 python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 && py_ok "$candidate"; then
            PYTHON_BIN="$candidate"
            break
        fi
    done
fi

[ -n "$PYTHON_BIN" ] || die "Python 3.12 یا بالاتر پیدا نشد. لطفاً Python 3.12+ نصب کنید."

say "پوشه پروژه: $PROJECT_DIR"
say "مفسر Python: $PYTHON_BIN ($("$PYTHON_BIN" -c 'import platform; print(platform.python_version())'))"
say "پوشه محیط مجازی: $VENV_DIR"
say "کاربر اجرای سرویس: $RUN_USER"

# ------------------------------------------------------------
# 1) محیط مجازی
# ------------------------------------------------------------
if [ ! -x "$VENV_DIR/bin/python" ]; then
    say "ساخت محیط مجازی در $VENV_DIR"
    "$PYTHON_BIN" -m venv "$VENV_DIR" || die "ساخت محیط مجازی ناموفق بود. روی Debian/Ubuntu نصب کنید: sudo apt install python3-venv"
else
    say "محیط مجازی از قبل موجود است."
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

python -m pip --version >/dev/null 2>&1 || python -m ensurepip --upgrade >/dev/null 2>&1 || true

# ------------------------------------------------------------
# 2) نصب بسته‌ها: اول آفلاین، سپس در صورت نیاز آنلاین
# ------------------------------------------------------------
installed=0

if [ -d "$WHEELS_DIR" ] && compgen -G "$WHEELS_DIR/*.whl" >/dev/null; then
    say "نصب آفلاین بسته‌ها از پوشه wheels"
    if python -m pip install --disable-pip-version-check --no-index \
        --find-links "$WHEELS_DIR" -r "$REQUIREMENTS"; then
        installed=1
    else
        warn "نصب آفلاین کامل نشد (احتمالاً نسخه Python یا معماری سیستم با فایل‌های wheels سازگار نیست)."
    fi
else
    warn "پوشه wheels خالی یا موجود نیست."
fi

if [ "$installed" -eq 0 ]; then
    if [ "$ALLOW_ONLINE" -eq 1 ]; then
        say "نصب آنلاین بسته‌ها از PyPI"
        python -m pip install --disable-pip-version-check -r "$REQUIREMENTS"
    else
        die "نصب آفلاین ممکن نشد و حالت آفلاین (--offline) فعال است."
    fi
fi

python -c 'import django' >/dev/null 2>&1 || die "Django نصب نشد."

# ------------------------------------------------------------
# 3) فایل تنظیمات محیطی .env
# ------------------------------------------------------------
if [ ! -f "$PROJECT_DIR/.env" ]; then
    say "ساخت فایل .env با کلید امنیتی تصادفی"
    SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"

    # می‌توانید با SERVER_IP=1.2.3.4 یا DJANGO_ALLOWED_HOSTS=... مقدارها را از قبل تعیین کنید.
    ALLOWED_HOSTS_VALUE="${DJANGO_ALLOWED_HOSTS:-*}"
    CSRF_VALUE="${DJANGO_CSRF_TRUSTED_ORIGINS:-http://127.0.0.1:8000,http://localhost:8000}"
    if [ -n "${SERVER_IP:-}" ]; then
        CSRF_VALUE="${CSRF_VALUE},http://${SERVER_IP}:${GUNICORN_BIND##*:}"
    fi

    umask 077
    cat > "$PROJECT_DIR/.env" <<ENVEOF
# تنظیمات محیطی سامانه مدیریت ساختمان
# برای استفاده از دامنه/آی‌پی خودتان این مقدارها را اصلاح کنید.
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=${SECRET_KEY}
DJANGO_ALLOWED_HOSTS=${ALLOWED_HOSTS_VALUE}
DJANGO_CSRF_TRUSTED_ORIGINS=${CSRF_VALUE}
ENVEOF
    umask 022
    chmod 600 "$PROJECT_DIR/.env"
else
    say "فایل .env از قبل موجود است (دست‌نخورده می‌ماند)."
fi

mkdir -p "$PROJECT_DIR/media"

# ------------------------------------------------------------
# 4) migrate و collectstatic
# ------------------------------------------------------------
say "اجرای مهاجرت‌های دیتابیس"
python "$PROJECT_DIR/manage.py" migrate --noinput

say "جمع‌آوری فایل‌های استاتیک"
python "$PROJECT_DIR/manage.py" collectstatic --noinput

say "بررسی سلامت پروژه"
python "$PROJECT_DIR/manage.py" check

# اگر با sudo نصب می‌شود، فایل‌های ایجادشده باید متعلق به کاربر اجرای سرویس باشند.
if [ "$(id -u)" -eq 0 ] && [ "$RUN_USER" != "root" ]; then
    say "تنظیم مالکیت فایل‌های اجرایی برای $RUN_USER"
    chown -R "$RUN_USER:$RUN_GROUP" "$VENV_DIR" 2>/dev/null || true
    for path in "$PROJECT_DIR/db.sqlite3" "$PROJECT_DIR/.env" "$PROJECT_DIR/staticfiles" "$PROJECT_DIR/media"; do
        if [ -e "$path" ]; then
            chown -R "$RUN_USER:$RUN_GROUP" "$path" 2>/dev/null || true
        fi
    done
fi

# کاربر مدیر اختیاری: با تعریف این متغیرها به‌صورت خودکار ساخته می‌شود.
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    say "ساخت کاربر مدیر ارشد"
    DJANGO_SUPERUSER_EMAIL="${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" \
        python "$PROJECT_DIR/manage.py" createsuperuser --noinput \
        || warn "کاربر مدیر ساخته نشد (شاید از قبل وجود دارد)."
fi

# ------------------------------------------------------------
# 5) ساخت سرویس systemd
# ------------------------------------------------------------
if [ "$INSTALL_SERVICE" -eq 1 ]; then
    if ! command -v systemctl >/dev/null 2>&1 || [ ! -d /run/systemd/system ]; then
        warn "systemd در دسترس نیست؛ ساخت سرویس رد شد. برای اجرای دستی از start.sh یا gunicorn استفاده کنید."
        INSTALL_SERVICE=0
    fi
fi

if [ "$INSTALL_SERVICE" -eq 1 ]; then
    if [ "$(id -u)" -eq 0 ]; then
        SUDO=""
    elif command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
    else
        die "برای ساخت سرویس به sudo نیاز است (یا با --no-service اجرا کنید)."
    fi

    say "ساخت سرویس $SERVICE_NAME"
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

    say "فعال‌سازی و اجرای سرویس"
    $SUDO systemctl daemon-reload
    $SUDO systemctl enable "$SERVICE_NAME" >/dev/null 2>&1 || true
    $SUDO systemctl restart "$SERVICE_NAME"

    sleep 2
    $SUDO systemctl --no-pager --full status "$SERVICE_NAME" || true
fi

PORT="${GUNICORN_BIND##*:}"

printf '\n\033[1;32mنصب کامل شد.\033[0m\n'
cat <<DONE
آدرس سرویس: http://<server-ip>:${PORT}/
مدیریت سرویس:
  sudo systemctl status  ${SERVICE_NAME}
  sudo systemctl restart ${SERVICE_NAME}
  sudo journalctl -u ${SERVICE_NAME} -f

ساخت کاربر مدیر ارشد:
  cd "${PROJECT_DIR}"
  source "${VENV_DIR}/bin/activate"
  python manage.py createsuperuser

اجرای دستی (بدون systemd):
  cd "${PROJECT_DIR}"
  source "${VENV_DIR}/bin/activate"
  gunicorn --workers ${GUNICORN_WORKERS} --bind ${GUNICORN_BIND} Project_apartment_management.wsgi:application
DONE
