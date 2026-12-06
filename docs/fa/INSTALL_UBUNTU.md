# راهنمای نصب و بهره‌برداری روی سرور اوبونتو

سیستم‌عامل هدف: **Ubuntu 24.04 LTS** (پایتون ۳٫۱۲ به بالا).
معماری آزمایش‌شده: Nginx → Gunicorn → Django → SQLite.

> روش پیشنهادی، اسکریپت نصب خودکار است. مراحل دستی هم برای بازبینی، چیدمان
> سفارشی و یادگیری آورده شده است.

---

## ۱. پیش‌نیازها

| مورد | حداقل | پیشنهادی |
|---|---|---|
| سیستم‌عامل | Ubuntu 24.04 LTS | Ubuntu 24.04 LTS |
| پردازنده | ۱ هسته | ۲ هسته |
| حافظه | ۱ گیگابایت | ۲ گیگابایت |
| دیسک | ۵ گیگابایت | ۲۰ گیگابایت + پشتیبان |
| دسترسی | root/sudo و SSH | کلید SSH و کاربر sudo غیر-root |
| شبکه | خروجی HTTPS (PyPI و Let's Encrypt) | + دامنه |

پورت‌های ورودی **۲۲ (SSH)، ۸۰ و ۴۴۳** را در فایروال ارائه‌دهنده باز کنید.
پورت ۸۰۰۰ را عمومی نکنید؛ Gunicorn روی `127.0.0.1` گوش می‌دهد.

## ۲. DNS

رکورد `A` (و در صورت وجود IPv6، رکورد `AAAA`) بسازید:

```text
example.com      A    203.0.113.10
www.example.com  A    203.0.113.10
```

بررسی انتشار:

```bash
dig +short example.com
```

تا وقتی دامنه به سرور اشاره نکند، صدور گواهی HTTPS شکست می‌خورد.

## ۳. نصب خودکار (پیشنهادی)

روی سرور:

```bash
curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
sudo bash install.sh
```

پرسش‌ها:

- **نام دامنه** – خالی بگذارید تا با IP سرور و HTTP کار کند (برای عملیاتی
  توصیه نمی‌شود).
- **نام کاربری/ایمیل/رمز مدیر** – اگر رمز خالی بماند، تصادفی ساخته و یک‌بار
  در پایان نمایش داده می‌شود.
- **نام ساختمان** – در سربرگ و صفحهٔ قوانین نمایش داده می‌شود.
- **شماره کارت صندوق / نام صاحب کارت** – اختیاری، در صفحهٔ قوانین.

نمونهٔ کاملاً غیرتعاملی:

```bash
sudo DOMAIN=example.com \
     ADMIN_EMAIL=admin@example.com \
     ADMIN_PASSWORD='ChangeMe-123!' \
     ADMIN_USERNAME=admin \
     BUILDING_NAME='ساختمان من' \
     BUILDING_CARD_NUMBER='0000000000000000' \
     BUILDING_CARD_OWNER='صندوق ساختمان' \
     bash install.sh
```

متغیرهای مفید نصب‌کننده:

| متغیر | پیش‌فرض | کاربرد |
|---|---|---|
| `APP_DIR` | `/opt/apartment-management` | ریشهٔ نصب |
| `APP_USER` | `apartment` | کاربر سیستمی |
| `PORT` | `8000` | پورت محلی Gunicorn |
| `BRANCH` | `main` | شاخهٔ Git |
| `REPO_URL` | همین مخزن GitHub | منبع |
| `ENABLE_UFW` | `1` | پیکربندی فایروال |
| `RECONFIGURE` | `0` | با `1` فایل `.env` بازنویسی می‌شود |
| `USE_LOCAL_SOURCE` | `0` | با `1` از نسخهٔ محلی کپی می‌کند نه کلون |
| `SKIP_APT` | `0` | با `1` از apt صرف‌نظر می‌کند |

در پایان، اسکریپت نشانی سایت، نشانی ادمین، مسیر برنامه و (در صورت تولید)
رمز مدیر را چاپ می‌کند.

### اسکریپت چه می‌کند؟

۱. نصب پایتون، venv، pip، Git، Nginx، SQLite، UFW، certbot، OpenSSL و rsync.
۲. ساخت کاربر سیستمی `apartment`.
۳. کلون مخزن در `/opt/apartment-management/app` (یا به‌روزرسانی آن).
۴. ساخت `/opt/apartment-management/venv` و نصب `requirements.txt`.
۵. نوشتن `/opt/apartment-management/app/.env` (دسترسی ۶۰۰، کلید تصادفی).
۶. اجرای `migrate`، `collectstatic` و `createsuperuser`.
۷. نصب و راه‌اندازی `/etc/systemd/system/apartment.service`.
۸. نوشتن `/etc/nginx/sites-available/apartment-management`.
۹. فعال‌سازی قواعد UFW برای SSH و Nginx.
۱۰. دریافت گواهی Let's Encrypt در صورت وجود دامنه و ایمیل، سپس فعال‌سازی
    کوکی امن و HSTS.

## ۴. نصب دستی

### ۴.۱ بسته‌های پایه و کاربر

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip git nginx sqlite3 \
                    ufw openssl curl ca-certificates certbot python3-certbot-nginx

sudo useradd --system --create-home --home-dir /home/apartment \
             --shell /usr/sbin/nologin apartment
sudo mkdir -p /opt/apartment-management
sudo chown apartment:apartment /opt/apartment-management
sudo chmod 755 /opt/apartment-management
```

### ۴.۲ کد منبع

```bash
sudo -u apartment git clone https://github.com/HadiJad/apartment-management.git \
    /opt/apartment-management/app
```

### ۴.۳ محیط پایتون

```bash
sudo -u apartment python3 -m venv /opt/apartment-management/venv
sudo -u apartment /opt/apartment-management/venv/bin/pip install --upgrade pip wheel
sudo -u apartment /opt/apartment-management/venv/bin/pip install \
    -r /opt/apartment-management/app/requirements.txt
```

### ۴.۴ پیکربندی

```bash
cd /opt/apartment-management/app
sudo -u apartment cp .env.example .env
sudo -u apartment nano .env
```

حداقل مقادیر عملیاتی:

```dotenv
DJANGO_SECRET_KEY=<خروجی: python3 -c "import secrets; print(secrets.token_urlsafe(64))">
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=example.com,www.example.com,203.0.113.10
DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
BUILDING_NAME=ساختمان من
BUILDING_CARD_NUMBER=
BUILDING_CARD_OWNER=
```

سپس:

```bash
sudo chown apartment:apartment .env
sudo chmod 600 .env
sudo -u apartment mkdir -p media
sudo chmod 750 media
```

### ۴.۵ دیتابیس، فایل‌های استاتیک و مدیر

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/python manage.py migrate --noinput
sudo -u apartment ../venv/bin/python manage.py collectstatic --noinput
sudo -u apartment ../venv/bin/python manage.py createsuperuser
sudo chmod 600 db.sqlite3
```

### ۴.۶ آزمایش دستی Gunicorn

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/gunicorn \
    --bind 127.0.0.1:8000 \
    Project_apartment_management.wsgi:application
```

با تونل SSH مسیر `http://127.0.0.1:8000` را ببینید و با `Ctrl+C` متوقف کنید.

### ۴.۷ سرویس systemd

```bash
sudo sed -e 's|__APP_USER__|apartment|g' \
         -e 's|__APP_DIR__|/opt/apartment-management|g' \
         -e 's|__PORT__|8000|g' \
         /opt/apartment-management/app/deploy/apartment.service.template \
    | sudo tee /etc/systemd/system/apartment.service >/dev/null

sudo systemctl daemon-reload
sudo systemctl enable --now apartment
sudo systemctl status apartment
```

### ۴.۸ Nginx

```bash
sudo sed -e 's|__DOMAIN__|example.com www.example.com|g' \
         -e 's|__APP_DIR__|/opt/apartment-management|g' \
         -e 's|__PORT__|8000|g' \
         /opt/apartment-management/app/deploy/nginx.conf.template \
    | sudo tee /etc/nginx/sites-available/apartment-management >/dev/null

sudo ln -sfn /etc/nginx/sites-available/apartment-management \
             /etc/nginx/sites-enabled/apartment-management
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Nginx فقط `/static/` را مستقیم سرو می‌کند و بقیه، از جمله `/media/`، به جنگو
می‌رود. **هرگز** برای `/media/` alias عمومی اضافه نکنید؛ رسیدها باید محافظت‌شده
بمانند.

### ۴.۹ HTTPS

```bash
sudo certbot --nginx -d example.com -d www.example.com --redirect
```

پس از موفقیت HTTPS، در `.env` تنظیم کنید:

```dotenv
DJANGO_SESSION_COOKIE_SECURE=True
DJANGO_CSRF_COOKIE_SECURE=True
DJANGO_SECURE_HSTS_SECONDS=31536000
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=True
```

ری‌استارت:

```bash
sudo systemctl restart apartment
sudo systemctl reload nginx
```

certbot تایمر تمدید خودکار نصب می‌کند؛ با
`systemctl list-timers | grep certbot` بررسی کنید.

### ۴.۱۰ فایروال

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable
sudo ufw status
```

اگر SSH روی پورت غیرمعمول است، **قبل از** فعال‌سازی UFW آن را مجاز کنید.

## ۵. پیکربندی پس از نصب

۱. در `/admin/` وارد شوید و واحدها را با متراژ و تعداد نفرات درست بسازید.
۲. برای هر واحد **تاریخ شروع شارژ** و **شارژ ماهانه** را تنظیم کنید.
۳. کاربران ساکن را در `/admin/auth/user/` بسازید و هرکدام را به واحدش وصل
   کنید. کاربران کارمند نیاز به **Staff status** و مدیران **Superuser status**
   دارند.
۴. صفحات `/units/`، `/expenses/` و `/monthly-charges/` را بررسی کنید.
۵. با حساب یک ساکن، یک رسید آزمایشی آپلود کنید و مطمئن شوید:
   - مالک آن را می‌بیند؛
   - ساکن دیگر خطای ۴۰۳ می‌گیرد؛
   - کاربر ناشناس به صفحهٔ ورود هدایت می‌شود.
۶. رمز مدیر تولیدشده را تغییر دهید.

## ۶. به‌روزرسانی

```bash
cd /opt/apartment-management/app
sudo -u apartment git pull --ff-only
sudo -u apartment ../venv/bin/pip install -r requirements.txt
sudo -u apartment ../venv/bin/python manage.py migrate
sudo -u apartment ../venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart apartment
```

قبل از به‌روزرسانی پشتیبان بگیرید. اگر نسخهٔ جدید متغیر `.env` اضافه کرده،
فایل را دستی به‌روز کنید (pull آن را بازنویسی نمی‌کند).

بازگشت:

```bash
cd /opt/apartment-management/app
sudo -u apartment git log --oneline -5
sudo -u apartment git checkout <previous-commit>
sudo -u apartment ../venv/bin/python manage.py migrate
sudo systemctl restart apartment
```

## ۷. پشتیبان‌گیری و بازیابی

```bash
sudo bash /opt/apartment-management/app/deploy/backup.sh
sudo bash /opt/apartment-management/app/deploy/restore.sh \
    /var/backups/apartment-management/apartment-YYYYmmdd-HHMMSS.tar.gz
```

آرشیو پشتیبان شامل نسخهٔ SQLite، `media/` و `.env` است، دسترسی ۶۰۰ دارد و پس
از ۱۴ روز پاک می‌شود. پیش از انتقال، رمزگذاری کنید:

```bash
openssl enc -aes-256-cbc -pbkdf2 -in backup.tar.gz -out backup.tar.gz.enc
```

بازیابی را دوره‌ای روی یک نسخهٔ آزمایشی تست کنید.

## ۸. پاک‌سازی داده‌ها (تحویل سرور / ساختمان جدید)

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/python manage.py reset_data --yes
```

با `--keep-users` حساب‌ها، با `--keep-media` فایل‌ها و با `--no-vacuum` فشرده‌سازی
SQLite را کنترل کنید. ساختار دیتابیس حفظ می‌شود.

سپس پشتیبان‌ها را حذف و کلید امنیتی را عوض کنید:

```bash
sudo rm -f /var/backups/apartment-management/apartment-*.tar.gz
sudo -u apartment sed -i "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')|" .env
sudo systemctl restart apartment
```

## ۹. رفع اشکال

| نشانه | راه‌حل |
|---|---|
| 502 Bad Gateway | `systemctl status apartment`؛ `journalctl -u apartment -n 100` |
| 400 Bad Request | افزودن دامنه به `DJANGO_ALLOWED_HOSTS` و ری‌استارت |
| خطای CSRF | افزودن `https://domain` به `DJANGO_CSRF_TRUSTED_ORIGINS` |
| ۴۰۴ استاتیک | `collectstatic`؛ بررسی alias در Nginx و `namei -l /opt/.../staticfiles` |
| عدم دسترسی به دیتابیس | `chown apartment:apartment db.sqlite3 && chmod 600 db.sqlite3` |
| database is locked | کاهش Worker، افزایش `DJANGO_DB_TIMEOUT` یا مهاجرت به PostgreSQL |
| حلقهٔ ورود | تا فعال‌شدن HTTPS، `*_COOKIE_SECURE` را خاموش کنید؛ ساعت را بررسی کنید |
| ۴۰۳ رسید | اتصال کاربر واردشده به واحد مالک در ادمین |
| خطای ۴۰۳ certbot | DNS به سرور دیگری اشاره می‌کند یا پورت ۸۰ بسته است |
| سرویس بالا نمی‌آید | دستور `ExecStart` را دستی با کاربر `apartment` اجرا کنید |

## ۱۰. چک‌لیست امنیتی

- [ ] `DJANGO_DEBUG=False`
- [ ] `DJANGO_SECRET_KEY` یکتا و `.env` با دسترسی ۶۰۰
- [ ] `ALLOWED_HOSTS` فقط میزبان‌های واقعی
- [ ] HTTPS فعال و HTTP به HTTPS هدایت می‌شود
- [ ] کوکی امن + HSTS پس از TLS فعال شده
- [ ] UFW فعال؛ فقط ۲۲/۸۰/۴۴۳ باز
- [ ] ورود SSH با کلید؛ در صورت امکان ورود با رمز غیرفعال
- [ ] دیتابیس ۶۰۰ و `media/` با ۷۵۰
- [ ] بدون `db.sqlite3`، `media/`، `.env` یا پشتیبان در Git
- [ ] رمز مدیر در مدیر رمز نگهداری می‌شود
- [ ] پشتیبان‌ها رمزگذاری و بازیابی آن‌ها تست شده
- [ ] به‌روزرسانی ماهانه اوبونتو و بسته‌های پایتون
- [ ] بازبینی `python manage.py check --deploy`
- [ ] در نظر گرفتن fail2ban یا محدودیت نرخ Nginx برای `/login/` و `/admin/`

## ۱۱. حذف نصب

```bash
sudo systemctl disable --now apartment
sudo rm -f /etc/systemd/system/apartment.service
sudo rm -f /etc/nginx/sites-enabled/apartment-management \
           /etc/nginx/sites-available/apartment-management
sudo nginx -t && sudo systemctl reload nginx
sudo rm -rf /opt/apartment-management
sudo userdel -r apartment 2>/dev/null || true
```

در صورت نیاز، گواهی را با
`sudo certbot delete --cert-name example.com` حذف کنید.
