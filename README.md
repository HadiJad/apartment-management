# Apartment Management / مدیریت ساختمان

Self-hosted, offline-first apartment and building management system built with
Django. Bilingual **Persian (Jalali calendar)** and **English (Gregorian
calendar)**, with a dark/light theme, monthly charges, shared expenses,
payments, and unpaid reports.

سامانه مدیریت ساختمان با Django؛ دوزبانه فارسی (تقویم جلالی) و انگلیسی
(تقویم میلادی)، کاملاً آفلاین، با شارژ ماهانه، هزینه‌های مشترک، تراکنش‌ها و
گزارش پرداخت‌نشده‌ها.

---

## Documentation / مستندات

- [فارسی — docs/README.fa.md](docs/README.fa.md)
- [English — docs/README.en.md](docs/README.en.md)

---

## Quick start / شروع سریع

Clone the repository and run the installer from the project root:

```bash
git clone https://github.com/HadiJad/apartment-management.git
cd apartment-management

# Full install: virtualenv + database + static files + systemd service
sudo bash install.sh

# Or prepare only (no systemd), useful for local development:
bash install.sh --no-service
```

The installer also creates a default admin user (`admin` / `asd+123`).
Change this password after the first login, or override it with
`ADMIN_USERNAME`, `ADMIN_PASSWORD`, and `ADMIN_EMAIL` before installing.

Then open `http://<server-ip>:8000/`.

Service management and safe updates:

```bash
bash start.sh      # start
bash stop.sh       # stop
bash restart.sh    # restart
sudo bash update.sh  # pull latest code from GitHub safely (data preserved)
bash uninstall.sh  # remove service (keeps data)
```

`update.sh` backs up `db.sqlite3`, `media/`, and `.env` to `backups/`
before updating, installs dependencies, runs migrations and `collectstatic`,
and restarts the systemd service. If anything fails it restores the previous
code and database. Project data is never overwritten or deleted during an
update.

The installer is **offline by default** and installs everything from the
bundled `wheels/` directory — no internet connection is required. Only if
those wheels do not match your Python version/architecture, pass `--online`
to allow a PyPI fallback.

نصب روی سرور: مخزن را clone کنید و از ریشه پروژه `sudo bash install.sh` را
اجرا کنید. اگر systemd ندارید از `--no-service` استفاده کنید. نصب‌کننده
به‌صورت پیش‌فرض و کاملاً **آفلاین** از `wheels/` نصب می‌کند و به اینترنت نیاز
ندارد؛ فقط در صورت ناسازگاری wheels با نسخه Python/معماری سیستم، با
`--online` اجازه نصب از PyPI بدهید.

برای بروزرسانی پروژه بدون از دست رفتن داده‌ها، از ریشه پروژه اجرا کنید:

```bash
sudo bash update.sh
```

این اسکریپت ابتدا از `db.sqlite3`، پوشه `media/` و فایل `.env` در پوشه
`backups/` نسخه پشتیبان می‌گیرد، سپس آخرین کد را از GitHub دریافت می‌کند،
وابستگی‌ها را نصب و `migrate` و `collectstatic` را اجرا می‌کند و سرویس را
ری‌استارت می‌کند. در صورت بروز خطا، نسخه قبلی کد و دیتابیس بازگردانی
می‌شود. داده‌های ثبت‌شده هرگز حذف یا بازنویسی نمی‌شوند.

---

## Features / امکانات

- Units & residents management / مدیریت واحدها و ساکنین
- Transactions with receipt upload / تراکنش‌ها با رسید
- Shared building expenses with unit shares / هزینه‌های مشترک و تسهیم
- Monthly charges / شارژ ماهانه
- Unpaid report with compact date filter / گزارش پرداخت‌نشده
- FA/EN language switcher (admin-controlled) / انتخاب زبان با کنترل مدیر
- Automatic first language by IP: Persian for Iran, English elsewhere
  (offline detection) / انتخاب خودکار زبان بر اساس IP: فارسی برای ایران و
  انگلیسی برای سایر کشورها (تشخیص آفلاین)
- Jalali ↔ Gregorian calendars / تقویم جلالی و میلادی
- Local fonts, icons, and pickers (no CDN) / فونت و آیکن محلی، بدون CDN
- Installable mobile PWA (standalone, home-screen icon, offline fallback) /
  قابلیت نصب روی موبایل به‌صورت PWA (نمایش تمام‌صفحه، آیکن روی صفحه اصلی و
  صفحه آفلاین)
- Safe one-command updates from GitHub (`update.sh`) / بروزرسانی امن با یک
  دستور از GitHub
- systemd service `django_apratment.service`

---

## Privacy / حریم خصوصی

Project data is **never** pushed to git: `db.sqlite3`, `media/`, logs,
`.env`, and local `backups/` are ignored. / داده‌های پروژه هرگز در گیت قرار
نمی‌گیرند.
