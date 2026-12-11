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

## Quick start (offline) / شروع سریع

The installer scripts live in the parent folder, next to the project:

```bash
cd /path/to/Apartment          # parent of Project_apartment_management
bash install.sh
source venv/bin/activate
cd Project_apartment_management
python manage.py createsuperuser
```

Then open `http://<server-ip>:8000/`.

Service management is also run from the parent folder:

```bash
bash start.sh      # start
bash stop.sh       # stop
bash restart.sh    # restart
bash uninstall.sh  # remove service (keeps data)
```

All dependencies are vendored in `Project_apartment_management/wheels/`; no
internet connection is required during installation.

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
