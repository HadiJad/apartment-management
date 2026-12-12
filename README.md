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

Create an admin user after installation:

```bash
source venv/bin/activate
python manage.py createsuperuser
```

Then open `http://<server-ip>:8000/`.

Service management:

```bash
bash start.sh      # start
bash stop.sh       # stop
bash restart.sh    # restart
bash uninstall.sh  # remove service (keeps data)
```

The installer first tries a fully **offline** install from `wheels/`. If the
wheel set is not compatible with your Python/architecture, it falls back to an
online `pip install` automatically. Use `bash install.sh --offline` to forbid
network access, or `--online` to allow the fallback explicitly.

نصب روی سرور: مخزن را clone کنید و از ریشه پروژه `sudo bash install.sh` را
اجرا کنید. اگر systemd ندارید از `--no-service` استفاده کنید. نصب‌کننده ابتدا
بسته‌ها را آفلاین از `wheels/` نصب می‌کند و در صورت ناسازگاری، به‌صورت خودکار
از PyPI نصب می‌کند.

---

## Features / امکانات

- Units & residents management / مدیریت واحدها و ساکنین
- Transactions with receipt upload / تراکنش‌ها با رسید
- Shared building expenses with unit shares / هزینه‌های مشترک و تسهیم
- Monthly charges / شارژ ماهانه
- Unpaid report with compact date filter / گزارش پرداخت‌نشده
- FA/EN language switcher (admin-controlled) / انتخاب زبان با کنترل مدیر
- Jalali ↔ Gregorian calendars / تقویم جلالی و میلادی
- Local fonts, icons, and pickers (no CDN) / فونت و آیکن محلی، بدون CDN
- systemd service `django_apratment.service`

---

## Privacy / حریم خصوصی

Project data is **never** pushed to git: `db.sqlite3`, `media/`, logs, and
`.env` are ignored. / داده‌های پروژه هرگز در گیت قرار نمی‌گیرند.
