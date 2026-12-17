# English Documentation — Apartment Management

> Version 3 — bilingual Persian/English, PWA mobile support, safe updates
> Project path: `Project_apartment_management`

This document describes every component of the project so you can safely
modify, extend, or remove parts later. For the Persian version see
`docs/README.fa.md`.

---

## 1. Overview

A Django application for apartment and building management:

- Units and residents management
- Payment transactions (cash, card transfer, deposit, ...)
- Shared building expenses and unit distribution
- Monthly charges for every unit
- Unpaid report with date-range filtering
- Bilingual Persian/English UI
- Jalali calendar in Persian, Gregorian calendar in English
- Dark/light theme
- Installable mobile PWA (standalone, home-screen icon, offline fallback)
- Safe one-command update/upgrade from GitHub (`update.sh`) preserving data
- Fully offline deployment on a Linux server

---

## 2. Directory structure

The install/run scripts live in the **repository root**, next to `manage.py`,
so cloning the repository is all you need:

```
apartment-management/           # repository root
├── install.sh                  # install + systemd service
├── update.sh                   # safe update from GitHub (keeps data)
├── start.sh / stop.sh / restart.sh / uninstall.sh
├── .env.example                # example environment file
├── venv/                       # virtual environment (created by install.sh)
├── manage.py
├── requirements.txt            # Python dependencies
├── wheels/                     # local .whl files for offline install
├── locale/en/...               # English translation (django.po / django.mo)
├── docs/
│   ├── README.fa.md
│   └── README.en.md
├── backups/                    # pre-update backups (local, ignored by git)
├── Project_apartment_management/   # project configuration
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apartment/                  # main application
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── pwa.py                  # serves /manifest.webmanifest and /sw.js
│   ├── admin.py
│   ├── context_processors.py
│   ├── middleware.py           # IP-based default language
│   ├── geoip.py                # offline Iran IP lookup
│   ├── data/
│   │   └── iran_ip_ranges.txt  # bundled IPv4/IPv6 ranges (no network)
│   ├── debt_calculator.py
│   ├── widgets.py
│   ├── templatetags/jalali_tags.py
│   ├── migrations/
│   ├── templates/
│   │   ├── base.html
│   │   └── apartment/...
│   └── static/
│       ├── apartment/manifest.webmanifest
│       ├── apartment/offline.html
│       ├── apartment/css/theme.css
│       ├── apartment/img/pwa-*.png
│       ├── apartment/js/sw.js
│       ├── apartment/js/pwa.js
│       ├── apartment/js/...
│       └── persian-timepicker/...
├── media/                      # uploaded files (never commit)
└── db.sqlite3                  # database (never commit)
```

The scripts automatically locate the project folder, so no manual path
configuration is needed.

---

## 3. Data models (`apartment/models.py`)

| Model | Purpose | Notes |
|-------|---------|-------|
| `Unit` | Building unit and resident info | Number, name, mobile, area, resident type, default monthly charge |
| `Transaction` | Unit financial transaction | Type, amount, date, time, tracking code, receipt |
| `BuildingExpense` | Shared building expense | Title, type, amount, split method, date |
| `UnitExpenseShare` | Each unit's share of an expense | Snapshot of amount/percent/area at creation time |
| `UnitMonthlyCharge` | Monthly charge per unit | Jalali year/month, amount, charge date |
| `SiteSettings` | Global settings | Singleton; controls language icon visibility |

### Important model notes

- `BuildingExpense.EXPENSE_TYPES` defines the fixed expense categories:
  water, electricity, gas, cleaning, boiler room, building charge, misc.
- `UnitExpenseShare` freezes each unit's share when the expense is created,
  so later changes to area or resident count do not affect old expenses.
- `SiteSettings` always has exactly one row with `pk=1`. Read it with
  `SiteSettings.get_solo()`.

### Add or change a model

1. Edit the model in `models.py`.
2. Run:
   ```bash
   source venv/bin/activate
   python manage.py makemigrations apartment
   python manage.py migrate
   ```
3. Register/tune it in `admin.py` if it must appear in Django admin.
4. Update `views.py` and templates if the new field is displayed.

### Remove a model

Handle dependent ForeignKeys first, then delete the model and run
`makemigrations` and `migrate`. **Always back up the database before removal.**

---

## 4. Project settings (`Project_apartment_management/settings.py`)

Key settings:

- `LANGUAGE_CODE = 'fa'`
- `LANGUAGES = [('fa','فارسی'),('en','English')]`
- `LOCALE_PATHS = [BASE_DIR / 'locale']`
- `TIME_ZONE = 'Asia/Tehran'`
- `USE_I18N = True`, `USE_TZ = True`
- `LocaleMiddleware` is placed after `SessionMiddleware`.
- `apartment.middleware.IPLanguageMiddleware` is placed right after
  `LocaleMiddleware` and applies the IP-based default language.
- `GEO_LANGUAGE_DETECTION` and `GEO_LANGUAGE_TRUST_X_FORWARDED_FOR` enable
  and tune the offline IP detection.
- `STATIC_ROOT = BASE_DIR / 'staticfiles'`
- `STORAGES['staticfiles']` uses WhiteNoise `CompressedStaticFilesStorage`
- `WhiteNoiseMiddleware` serves static files in production
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` are read from environment variables

Environment variables (`.env` is generated by `install.sh`):

```
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=...
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
GEO_LANGUAGE_DETECTION=1
GEO_LANGUAGE_TRUST_X_FORWARDED_FOR=1
```

---

## 5. Bilingual UI and calendars

### 5.1 Language switcher

- The switcher lives in `apartment/templates/apartment/_language_switcher.html`.
- The submenu contains `FA + Iran flag` and `EN + UK flag`.
- It submits to Django's standard `/i18n/setlang/` endpoint.
- Flags are local SVG files in `static/apartment/img/` (fully offline).
- The selected language is stored in the Django language cookie.

### 5.1.1 Automatic first language by IP (offline)

Persian is the default language of the project. Before the user chooses a
language, `apartment.middleware.IPLanguageMiddleware` decides:

| Client IP | Initial language |
|-----------|------------------|
| Iranian public IP | Persian (`fa`) |
| Non-Iranian public IP | English (`en`) |
| Private / loopback / LAN IP | Persian (`fa`) |
| IP data unavailable | Persian (`fa`) |

Rules:

- An explicit selection with the language switcher (the Django
  `django_language` cookie) always wins and is never overridden.
- Detection uses the bundled `apartment/data/iran_ip_ranges.txt`
  (IPv4 + IPv6). **No external API and no internet request is made.**
- Behind a reverse proxy the real IP is read from `X-Forwarded-For` or
  `X-Real-IP`. Set `GEO_LANGUAGE_TRUST_X_FORWARDED_FOR=0` if the app is
  exposed directly and those headers should be ignored.
- Set `GEO_LANGUAGE_DETECTION=0` to disable the feature entirely (the project
  then always uses `LANGUAGE_CODE = 'fa'`).

### 5.2 Showing or hiding the language icon

`SiteSettings.show_language_switcher` controls visibility:

- Default: `False` (hidden from regular users)
- Staff/superusers always see it so they can manage the setting.
- Settings page: `/settings/` (superuser only)
- Django admin: "Site settings" section

The logic is in `apartment/context_processors.py` and exposes these
variables to every template:

- `show_language_switcher`
- `current_language` and `current_language_meta`
- `is_rtl`
- `active_calendar` (`jalali` or `gregorian`)
- `language_options`

### 5.3 Dates in templates

Use `apartment/templatetags/jalali_tags.py`:

```django
{% load jalali_tags %}
{% local_date obj.date %}          {# Persian: ۱۴۰۵/۰۹/۰۵ — English: 2026-11-26 #}
{{ obj.time|local_time:"H:i" }}    {# Persian or Latin digits based on language #}
{{ obj.amount|local_digits }}      {# Persian digits in Persian mode #}
```

- `form_date` returns a value suitable for form inputs:
  - Persian: `1405/09/05`
  - English: `2026-11-26`
- If you call a model's `get_jalali_date()` directly, it always returns
  Jalali. Use `local_date` for bilingual output.

### 5.4 Parsing user-entered dates

In `apartment/views.py`:

```python
parse_input_date(value)          # year < 1700 => Jalali, otherwise Gregorian
localized_date_string(date)      # language-aware string output
localized_number(value)          # language-aware formatted number
```

All date forms (transactions, expenses, report filters) use these helpers,
so both calendar formats are accepted.

### 5.5 Date and time pickers

- Persian: `persianDatepicker` + `persian-timepicker` (local, offline)
- English: native `input type="date"` and `input type="time"`
- `static/apartment/js/i18n.js` converts inputs based on
  `data-active-language`.
- `static/apartment/js/en-translator.js` translates remaining Persian
  strings (including AJAX-injected text) when English is active.

### 5.6 Adding a new translation

1. Mark the template string: `{% translate "Persian text" %}`.
2. Run:
   ```bash
   source venv/bin/activate
   python manage.py makemessages -l en
   ```
3. Fill in `locale/en/LC_MESSAGES/django.po`.
4. Compile:
   ```bash
   python manage.py compilemessages
   ```
5. For dynamic/JS strings, add a new key to the dictionary in
   `static/apartment/js/en-translator.js`.

### 5.7 Mobile PWA support

The project can be installed on Android/iOS as a Progressive Web App:

- `apartment/static/apartment/manifest.webmanifest` defines app name, icons,
  colors, `display: standalone`, and `scope: /`.
- `/manifest.webmanifest` and `/sw.js` are served from the site root by
  `apartment/pwa.py`; `sw.js` gets `Service-Worker-Allowed: /` so it controls
  the whole site.
- Icons: `pwa-192.png`, `pwa-512.png`, `pwa-maskable-512.png`, and
  `apple-touch-icon.png` under `apartment/static/apartment/img/`.
- `static/apartment/js/pwa.js` registers the service worker on `base.html`
  and `login.html`.
- The service worker caches only static assets (CSS/JS/fonts) and an offline
  fallback page (`offline.html`). It never caches `media/`, admin pages, or
  financial/AJAX responses. Page navigations are always network-first.
- On mobile browsers use "Add to Home Screen" / "Install app" to launch it in
  standalone mode. Installing requires HTTPS, or `localhost` during testing.

After changing `manifest.webmanifest`, `sw.js`, or cached static assets,
increase `CACHE_NAME` in `sw.js` and run `collectstatic` + service restart.

---

## 6. URLs and views (`apartment/urls.py`, `views.py`)

| URL | Name | Access | Purpose |
|-----|------|--------|---------|
| `/` | `home` | authenticated | Dashboard |
| `/login/`, `/logout/` | `login`, `logout` | public | Authentication |
| `/manifest.webmanifest` | `pwa_manifest` | public | PWA manifest |
| `/sw.js` | `service_worker` | public | PWA service worker |
| `/units/` | `unit_list` | authenticated | Unit list |
| `/units/create/` | `unit_create` | staff | Create unit |
| `/units/<id>/edit/` | `unit_update` | staff | Edit unit |
| `/units/<id>/delete/` | `unit_delete` | staff | Delete unit |
| `/transactions/` | `transaction_list` | authenticated | List/filter transactions |
| `/transactions/create/` | `transaction_create` | authenticated | Create transaction |
| `/transactions/<id>/edit/` | `transaction_update` | authenticated | Edit transaction |
| `/expenses/` | `expense_list` | staff | Expense list |
| `/expenses/create/` | `expense_create` | staff | Create expense |
| `/expenses/edit/<id>/` | `expense_edit` | staff | Edit expense |
| `/monthly-charges/` | `monthly_charge_list` | authenticated | Charge list |
| `/monthly-charges/create/` | `create_monthly_charges` | authenticated | Create monthly charge |
| `/reports/unpaid/` | `unpaid_report` | authenticated | Unpaid report |
| `/settings/` | `site_settings` | superuser | Site settings |
| `/admin/` | — | staff | Django admin |

### Add a new page

1. Write the view in `views.py` (with `@login_required` or
   `@staff_member_required` if needed).
2. Add the route in `apartment/urls.py`.
3. Create the template under `apartment/templates/apartment/` extending
   `base.html`.
4. Add a link in `base.html` if needed.

### Remove a page

Remove the route from `urls.py` and delete the related view/template.
Also check menu links in `base.html`.

---

## 7. Debt calculation (`apartment/debt_calculator.py`)

- Input: `unit`, `start_date`, `end_date` (Jalali or Gregorian)
- Monthly charges come from `UnitMonthlyCharge`.
- Building expenses come from `UnitExpenseShare`.
- Payments are deducted from `Transaction`.
- Output: list of debts, total debt, and `has_any_debt`.
- If `Unit.charge_start_date` is set, charges before that date are ignored.

To change calculation rules, edit this file; reports and transaction pages
will automatically use the new logic.

---

## 8. Install and run

### Requirements

- Linux with `bash` (for the service: `systemd` and `sudo`)
- Python 3.12 or newer
- `sudo` access to create the service (optional with `--no-service`)

### Install

```bash
git clone https://github.com/HadiJad/apartment-management.git
cd apartment-management

sudo bash install.sh
```

The script automatically:

1. Creates the `venv` virtual environment in the repository root.
2. Installs packages **offline** from `wheels/`. No network is used. If the
   wheels are not compatible with your Python version or architecture, run
   `bash install.sh --online` to allow a PyPI fallback.
3. Generates `.env` and a random secret key in the repository root.
4. Runs `migrate` and `collectstatic`.
5. Creates `/etc/systemd/system/django_apratment.service`.
6. Enables and starts the service.
7. Creates the default admin user `admin` / `asd+123` (override with
   `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ADMIN_EMAIL`; change the password after
   first login).

### Safe update from GitHub

```bash
cd apartment-management
sudo bash update.sh
```

`update.sh`:

1. Fetches the latest `main` branch from `origin` (GitHub).
2. Stops the systemd service (when installed) for a consistent backup.
3. Backs up `db.sqlite3` (online SQLite backup), `media/`, and `.env` into
   `backups/update-<timestamp>/`.
4. Saves local tracked modifications in `git stash` and resets the code to
   the latest commit. Ignored user data (`db.sqlite3`, `media/`, `.env`,
   `venv/`, `staticfiles/`) is never touched.
5. Reinstalls dependencies (offline `wheels/` first), runs `migrate`,
   `collectstatic`, and `manage.py check`.
6. Restarts the service. On any failure, the previous code and database are
   restored automatically.

Options: `--online`, `--offline`, `--branch NAME`, `--no-restart`,
`--no-backup`, `--help`. Environment overrides: `REMOTE`, `BRANCH`,
`VENV_DIR`, `BACKUP_DIR`, `SERVICE_NAME`, `RUN_USER`.

Old backups are kept in `backups/` for manual cleanup. They are ignored by
git and never uploaded to GitHub.

### Service management

```bash
bash start.sh
bash stop.sh
bash restart.sh
sudo bash update.sh
sudo systemctl status django_apratment
sudo journalctl -u django_apratment -f
```

### Uninstall

```bash
bash uninstall.sh          # removes only the service; data is kept
bash uninstall.sh --purge  # also removes venv and staticfiles
```

> `db.sqlite3`, `media/`, and `.env` are never deleted automatically.

### Manual run (development)

```bash
cd /path/to/apartment-management
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

---

## 9. Static files and offline operation

- Bootstrap, jQuery, FontAwesome, the Persian date picker, and the time
  picker are all local.
- No CDN is used.
- The Persian Vazirmatn font lives in `static/persian-timepicker/fonts/`.
- IP-based language detection uses a bundled local data file
  (`apartment/data/iran_ip_ranges.txt`); it never calls an online service.
- `collectstatic` writes to `staticfiles/` and WhiteNoise serves it.

If you add a new static file:

1. Place it under `apartment/static/...`.
2. Reference it with `{% static 'path/file' %}`.
3. Run `python manage.py collectstatic --noinput`.

---

## 10. Data, backups, and privacy

- Default database: `db.sqlite3` (ignored by git).
- Uploaded files: `media/` (ignored by git).
- Backup:
  ```bash
  cp db.sqlite3 backup-$(date +%F).sqlite3
  tar czf media-backup-$(date +%F).tar.gz media/
  ```
- Update backups: `update.sh` writes local copies to `backups/`, which is
  ignored by git. Delete old backup folders manually if disk space is limited.
- **No project data is uploaded to GitHub.** `.gitignore` covers
  `*.sqlite3`, `*.sqbpro`, `media/`, `staticfiles/`, `backups/`, `*.log`,
  and `.env`.

---

## 11. Troubleshooting

| Problem | Solution |
|---------|----------|
| 400 Bad Request | Check `DJANGO_ALLOWED_HOSTS` in `.env`. |
| Static files do not load | Run `collectstatic` and restart the service. |
| Persian date is wrong | Input must be Jalali `YYYY/MM/DD` or Gregorian `YYYY-MM-DD`. |
| Language icon is missing | Enable it on `/settings/`. |
| English translation is not applied | Run `python manage.py compilemessages` and restart. |
| Service will not start | Check `sudo journalctl -u django_apratment -n 100`. |
| PWA install/update prompt is missing | Use HTTPS (or localhost), run `collectstatic`, restart the service, and reload; increase `CACHE_NAME` in `sw.js` after asset changes. |
| Update fails or is interrupted | `update.sh` restores the previous code/database; inspect the `backups/update-*` folder and re-run with `--online` if pip wheels do not match. |

---

## 12. Security

- Use `DJANGO_DEBUG=0` in production (the installer does this).
- Keep `SECRET_KEY` in `.env`; never commit it.
- For HTTPS, update `CSRF_TRUSTED_ORIGINS` and security settings.
- Only `superuser` can access the site settings page.
- The installer creates a default admin (`admin` / `asd+123`); change this
  password immediately after the first login, or set `ADMIN_PASSWORD` before
  running `install.sh`.
