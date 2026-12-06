# Apartment Management — Full Project Documentation

Version: 1.0 · Last updated: 2026-12-06 · Maintainer: HadiJad

This document explains every part of the project so it can be maintained,
extended and deployed by someone who did not write it. A full Persian
translation is available at
[docs/fa/PROJECT_DOCUMENTATION.md](../fa/PROJECT_DOCUMENTATION.md).

---

## Table of contents

1. [Purpose and scope](#1-purpose-and-scope)
2. [Feature overview](#2-feature-overview)
3. [Roles and permissions](#3-roles-and-permissions)
4. [Technology stack](#4-technology-stack)
5. [Repository layout](#5-repository-layout)
6. [Request lifecycle](#6-request-lifecycle)
7. [Data model](#7-data-model)
8. [Business logic](#8-business-logic)
9. [URL map and views](#9-url-map-and-views)
10. [Templates and frontend](#10-templates-and-frontend)
11. [Static assets](#11-static-assets)
12. [Django admin](#12-django-admin)
13. [Configuration reference](#13-configuration-reference)
14. [Database migrations](#14-database-migrations)
15. [Tests](#15-tests)
16. [Local development](#16-local-development)
17. [Production deployment](#17-production-deployment)
18. [Operations: updates, backup, restore](#18-operations-updates-backup-restore)
19. [Security and privacy](#19-security-and-privacy)
20. [Troubleshooting](#20-troubleshooting)
21. [Known limitations and roadmap](#21-known-limitations-and-roadmap)
22. [Contributing and license](#22-contributing-and-license)

---

## 1. Purpose and scope

The system manages the finances of a single residential building:

- who lives in each unit;
- how much monthly charge each unit owes;
- shared building expenses and how they are split;
- which payments have been made against which debt;
- which debts are still unpaid.

It is intentionally a **single-building** application. There is no
multi-tenant/organization layer. Each installation serves one building (one
SQLite database). Amounts are stored as integers in **Rial**.

## 2. Feature overview

| Area | Capability |
|---|---|
| Units | Create/edit/delete units, owner/tenant/vacant, area, family members, mobile, bank card, linked login |
| Monthly charge | Create one charge per unit per Jalali month; snapshot amount; start-date cutoff |
| Building expenses | 7 titles/types; optional image attachment; edit & delete |
| Expense splitting | Equal, area, family-member count (per expense), direct fund payment |
| Payments | Receipt image, card number, tracking code, SMS text, Jalali date/time |
| Debt control | Per-debt linking, overpayment prevention, duplicate detection |
| Reports | Unpaid matrix per unit/expense, AJAX detail |
| Legacy support | Manual allocation of unlinked old payments |
| Accounts | Superuser/staff and resident roles; password change; 15-minute idle logout |
| Privacy | Login-protected media, environment secrets, one-command data wipe |

## 3. Roles and permissions

| Capability | Resident | Staff / Superuser |
|---|---|---|
| Login, logout, change own password | ✅ | ✅ |
| Home dashboard | Rules page | Statistics cards |
| Units list / create / edit / delete | ❌ | ✅ |
| Own unit's transactions | ✅ | ✅ (all units) |
| Create payment for own unit | ✅ | ✅ (any unit) |
| Edit/delete own payment | ✅ | ✅ (any) |
| Expenses list/create/edit/delete | ❌ | ✅ |
| Expense distribution detail | ❌ | ✅ |
| Monthly charges list/create/delete | ❌ | ✅ |
| Unpaid report | Own unit only | All units |
| Manual allocation | ❌ | ✅ |
| Card-number lookup API | Own unit only | Any unit |
| Receipt / attachment files | Own receipts + expense attachments | All |
| Django admin | ❌ | Staff only |

Implementation details:

- `Unit.user` is a `OneToOneField`, so one resident login belongs to at most
  one unit. Views resolve the resident's unit with `request.user.unit`.
- Staff pages use `@staff_member_required`; unauthorized users are redirected
  to login or receive HTTP 403.
- Residents are filtered at query level, not only in templates.
- `protected_media` checks login, path traversal, and ownership. Expense
  attachments are visible to any authenticated user (consistent with the
  expense list), receipts only to the owning unit and staff.

## 4. Technology stack

| Component | Version / note |
|---|---|
| Python | 3.12+ (tested with 3.14) |
| Django | 6.0.6 |
| Database | SQLite 3 (WAL not enabled; default rollback journal) |
| WSGI server | Gunicorn 27 |
| Reverse proxy | Nginx |
| Image handling | Pillow 13 |
| Jalali dates | jdatetime 6.1 |
| Relative dates | python-dateutil 4 |
| Frontend | Bootstrap 5, Font Awesome Free 5.15.4, jQuery, Persian Datepicker, custom timepicker |
| OS target | Ubuntu 24.04 LTS |

Dependencies are pinned in `requirements.txt`.

## 5. Repository layout

```text
apartment-management/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
├── README.md / README.fa.md
├── Project_apartment_management/      # Django project package
│   ├── settings.py                    # env-driven configuration
│   ├── urls.py                        # admin, protected media, app URLs
│   ├── asgi.py / wsgi.py
├── apartment/                         # the single Django app
│   ├── models.py                      # 5 domain models
│   ├── views.py                       # pages, APIs, protected media
│   ├── urls.py                        # app URL map
│   ├── admin.py                       # Unit / Transaction admin
│   ├── debt_calculator.py             # central debt calculation
│   ├── widgets.py                     # Persian time widget
│   ├── context_processors.py          # building branding
│   ├── tests.py                       # 20 automated tests
│   ├── migrations/                    # 22 schema migrations
│   ├── management/commands/reset_data.py
│   ├── templatetags/jalali_tags.py
│   ├── templates/
│   │   ├── base.html
│   │   └── apartment/*.html
│   └── static/
│       ├── apartment/                 # bootstrap, jquery, pickers, fonts
│       └── persian-timepicker/
├── deploy/
│   ├── install_ubuntu.sh
│   ├── apartment.service.template
│   ├── nginx.conf.template
│   ├── gunicorn.conf.py
│   ├── backup.sh
│   └── restore.sh
├── docs/en/ , docs/fa/
├── media/                             # uploads (ignored by Git)
├── staticfiles/                       # collectstatic output (ignored)
└── db.sqlite3                         # local database (ignored)
```

## 6. Request lifecycle

```text
Browser
  │ HTTPS
  ▼
Nginx (TLS, static files, reverse proxy)
  │ http://127.0.0.1:8000
  ▼
Gunicorn (N workers)
  │ WSGI
  ▼
Django
  ├── URL resolver (project → apartment)
  ├── Authentication / CSRF / session middleware
  ├── View (login/staff check, query ORM, business logic)
  ├── Template (RTL HTML)
  └── SQLite (db.sqlite3)        media/ (private uploads)
```

Nginx serves only `/static/`. Everything else, including `/media/`, is proxied
to Django so that receipt access can be authorized.

## 7. Data model

All tables are created by the `apartment` app migrations.

### 7.1 Unit (`apartment_unit`)

| Field | Type | Notes |
|---|---|---|
| `unit_number` | PositiveInteger, unique | ordering key |
| `first_name`, `last_name` | Char(100) | resident name |
| `mobile` | Char(15) | free format |
| `resident_type` | Char(10) | `owner` / `tenant` / `vacant` |
| `family_members_count` | PositiveSmallInteger | used by `members` split as a default, but per-expense values override |
| `area` | Decimal(6,2) | square metres |
| `bank_card_number` | Char(19) | resident's card |
| `monthly_charge` | PositiveBigInteger, default 1,000,000 | default amount for new monthly charges |
| `charge_start_date` | Date, nullable | no charge before this date |
| `user` | OneToOne → auth.User, nullable | resident login |
| `created_at`, `updated_at` | DateTime | automatic |

### 7.2 UnitMonthlyCharge (`apartment_unitmonthlycharge`)

| Field | Type | Notes |
|---|---|---|
| `unit` | FK → Unit, cascade | |
| `jalali_year`, `jalali_month` | PositiveSmallInteger | 1–12 |
| `charge_date` | Date (Gregorian) | first day of the Jalali month |
| `amount` | PositiveBigInteger | snapshot of the charge |
| `created_at`, `updated_at` | DateTime | |

Constraint: `unique(unit, jalali_year, jalali_month)`.
Computed properties: `calculated_paid_amount`, `remaining_debt`, `is_paid`,
`payment_status` (unpaid / partial / settled / overpaid), `title`.

### 7.3 BuildingExpense (`apartment_buildingexpense`)

| Field | Type | Notes |
|---|---|---|
| `title` | Char(200), choices | one of 7 Persian titles |
| `amount` | BigInteger ≥ 0 | total Rial |
| `expense_type` | Char(20) | water, electricity, gas, boiler, cleaning, charge, misc |
| `description` | Text, nullable | |
| `attachment` | ImageField → `media/expenses/` | optional |
| `date` | Date (Gregorian) | |
| `time` | Time, nullable | |
| `split_method` | Char(20) | equal, area, members, direct |
| `created_at`, `updated_at` | DateTime | |

### 7.4 UnitExpenseShare (`apartment_unitexpenseshare`)

| Field | Type | Notes |
|---|---|---|
| `expense` | FK → BuildingExpense, cascade | |
| `unit` | FK → Unit, cascade | |
| `share_amount` | PositiveBigInteger | Rial owed by this unit |
| `members_count` | PositiveInteger, nullable | snapshot when split by members |
| `created_at`, `updated_at` | DateTime | |

Constraint: `unique(expense, unit)`. Computed properties mirror
`UnitMonthlyCharge` (`remaining_debt`, `payment_status`, …).

### 7.5 Transaction (`apartment_transaction`)

| Field | Type | Notes |
|---|---|---|
| `unit` | FK → Unit, cascade | payer unit |
| `expense_share` | FK → UnitExpenseShare, `PROTECT`, nullable | one debt type |
| `monthly_charge` | FK → UnitMonthlyCharge, `PROTECT`, nullable | the other debt type |
| `amount` | PositiveBigInteger | Rial paid |
| `transaction_type` | Char(20) | same choices as expense types |
| `card_number` | Char(16) | payer card |
| `transaction_date` | Date (Gregorian) | Jalali in the UI |
| `transaction_time` | Time | |
| `receipt_image` | ImageField → `media/transactions/` | required in the form |
| `tracking_code` | BigInteger, nullable | bank reference |
| `sms_text` | Text, nullable | pasted bank SMS |
| `created_at` | DateTime | |

Model-level `clean()` enforces:

1. exactly one of `expense_share` / `monthly_charge` is set;
2. the transaction unit equals the debt unit;
3. `transaction_type` equals the expense's `expense_type`;
4. payments linked to a monthly charge must have `type = charge`.

### 7.6 Relationships

```text
auth.User 1 ──── 0..1 Unit
Unit 1 ──── * UnitMonthlyCharge 1 ──── * Transaction
Unit 1 ──── * UnitExpenseShare  * ──── 1 BuildingExpense
Unit 1 ──── * Transaction
Transaction * ──── 0..1 UnitExpenseShare
Transaction * ──── 0..1 UnitMonthlyCharge
```

`PROTECT` on the payment foreign keys is why deleting a unit or an expense
must delete its transactions first (the views do this explicitly).

### 7.7 Legacy table

Old versions stored a flat `unit_share_details` table. It is not part of the
current schema. `reset_data` drops it if present so that no stale personal
data survives a wipe.

## 8. Business logic

### 8.1 Creating monthly charges

View: `create_monthly_charges` (staff only).

1. Read Jalali `year`, `month` and an optional fixed `charge_amount`.
2. Convert the first day of that Jalali month to Gregorian (`charge_date`).
3. For every unit:
   - skip if `unit.charge_start_date` is later than the selected month;
   - use the posted amount if provided, otherwise `unit.monthly_charge`;
   - `get_or_create(unit, jalali_year, jalali_month)` with the snapshot amount.
4. Existing charges are not modified; only missing ones are created.

Because the amount is copied into `UnitMonthlyCharge.amount`, later edits to
`Unit.monthly_charge` do not change historical months.

### 8.2 Splitting a building expense

Views: `add_building_expense` and `expense_edit` implement the same algorithm.

| Method | Formula |
|---|---|
| `equal` | `amount / number_of_units` |
| `area` | `amount / total_area × unit.area` |
| `members` | `amount / total_entered_members × unit_entered_members` |
| `direct` | `0` for every unit (paid from the building fund; not a debt) |

Each share is rounded to an integer Rial and stored in `UnitExpenseShare`.
For `members`, the form collects `members_<unit_id>` values and stores them in
`UnitExpenseShare.members_count`; the unit's own `family_members_count` is not
used for that expense.

Editing an expense recomputes **all** shares for all units and keeps existing
payment links. If a new share becomes smaller than what was already paid,
`remaining_debt` is clamped to zero (no automatic refund).

### 8.3 Debt calculation

Central function: `apartment/debt_calculator.py::calculate_unit_debts`.

Inputs: `unit`, optional `start_date`, `end_date` (Jalali or Gregorian
strings). Steps:

1. Load all `UnitMonthlyCharge` of the unit ordered by date.
2. Aggregate linked payments in one query (`Transaction.monthly_charge_id`).
3. Skip charges before `unit.charge_start_date`, or outside the report range.
4. `remaining = max(0, amount − paid)`.
5. Load `UnitExpenseShare` with its expense; skip `direct` expenses,
   zero shares, and expenses outside the report range.
6. Aggregate linked payments (`Transaction.expense_share_id`).
7. Sort by date and return `debts`, `status`, `has_any_debt`, `total_debt`.

**Isolation rule:** a payment is counted only for the exact debt it points to.
There is no cross-month, cross-expense, FIFO or “oldest debt first” logic.

### 8.4 Recording a payment

View: `transaction_create`.

1. Determine the unit: staff from the form, residents from `request.user.unit`.
2. Build a list of open debts (remaining > 0).
3. Validate the selected debt belongs to the unit and is not a `direct` expense.
4. Normalize Persian/Arabic digits and thousands separators in the amount.
5. Reject amount ≤ 0 and amount > remaining debt.
6. Convert the Jalali date to Gregorian.
7. Reject duplicates: same unit, amount, date, time, debt (and tracking code
   if supplied).
8. Call `Transaction.full_clean()` then `save()`.
9. Show a message with the new remaining amount.

### 8.5 Manual allocation of legacy payments

View: `transaction_allocation_view` (staff only).

- Lists payments where both `expense_share` and `monthly_charge` are null.
- The selected transaction must still be unlinked.
- For an expense share: transaction type must equal expense type.
- For a monthly charge: transaction type must be `charge`.
- Amount must not exceed the remaining debt.
- Sets one FK and clears the other, then runs `full_clean()`.

### 8.6 Deletion rules

| Action | Result |
|---|---|
| Delete transaction | Payment removed; debt becomes unpaid again |
| Delete monthly charge | All linked transactions deleted first, then the charge |
| Delete expense | Payments linked to its shares deleted, shares cascade, expense removed |
| Delete unit | All unit transactions deleted, then shares/charges/expense links cascade, unit removed |

### 8.7 Dates, numbers and time

- All database dates are Gregorian (`DateField`); the UI converts to Jalali
  with `jdatetime`.
- `clean_persian_numbers()` maps `۰۱۲۳۴۵۶۷۸۹` and `٠١٢٣٤٥٦٧٨٩` to ASCII.
- Amounts accept `,` and `٬`.
- The Jalali template filter is `to_jalali` (`{% load jalali_tags %}`).
- Time is stored as a naive `TimeField`; the Persian time picker submits
  `HH:MM`.
- Sessions expire after 15 minutes of inactivity and on browser close.

## 9. URL map and views

| URL | Name | View | Access |
|---|---|---|---|
| `/login/` | `login` | `login_view` | public |
| `/logout/` | `logout` | `logout_view` | any (POST recommended) |
| `/` | `home` | `home` | authenticated |
| `/units/` | `unit_list` | `unit_list_view` | staff |
| `/units/create/` | `unit_create` | `unit_create_view` | staff |
| `/units/<pk>/edit/` | `unit_update` | `unit_update_view` | staff |
| `/units/<pk>/delete/` | `unit_delete` | `unit_delete_view` | staff, POST |
| `/transactions/` | `transaction_list` | `transaction_list` | auth + scope |
| `/transactions/create/` | `transaction_create` | `transaction_create` | auth + scope |
| `/transactions/<pk>/edit/` | `transaction_update` | `transaction_update` | auth + owner |
| `/transactions/<pk>/delete/` | `transaction_delete` | `transaction_delete` | auth + owner |
| `/transactions/api/card-numbers/` | `transaction_card_numbers_api` | JSON | auth + scope |
| `/ajax/unit-card/<unit_id>/` | `get_unit_card` | JSON | auth + owner |
| `/transaction-debts/` | `transaction_debts_api` | JSON debts | auth + scope |
| `/api/debts/` | `transaction_debts_api` | same JSON | auth + scope |
| `/expenses/` | `expense_list` | `expense_list` | staff |
| `/expenses/create/` | `expense_create` | `add_building_expense` | staff |
| `/expenses/edit/<pk>/` | `expense_edit` | `expense_edit` | staff |
| `/expenses/delete/<pk>/` | `expense_delete` | `expense_delete` | staff |
| `/expenses/<expense_id>/distribution/` | `expense_distribution` | `expense_distribution_detail` | staff |
| `/reports/unpaid/` | `unpaid_report` | `unpaid_reports_view` | auth + scope |
| `/ajax/unpaid-detail/` | `unpaid_detail_api` | JSON | auth + scope |
| `/transaction-allocation/` | `transaction_allocation` | `transaction_allocation_view` | staff |
| `/monthly-charges/` | `monthly_charge_list` | `monthly_charge_list` | staff |
| `/monthly-charges/create/` | `create_monthly_charges` | `create_monthly_charges` | staff |
| `/monthly-charges/delete/<pk>/` | `monthly_charge_delete` | `monthly_charge_delete` | staff, POST |
| `/password-change/` | `password_change` | `PasswordChangeView` | auth |
| `/password-change/done/` | `password_change_done` | done page | auth |
| `/media/<path>` | `protected_media` | `protected_media` | auth + ownership |
| `/admin/` | — | Django admin | staff |

API response shapes:

- `transaction_debts_api`: `unit_id`, `unit_number`, `building_expenses[]`,
  `building_expenses_summary{share,paid,remaining}`, `charge{share,paid,
  remaining,debts[]}`, `has_*_debt`, `total_debt`.
- `unpaid_detail_api`: `unit_number`, `unpaid_items[{title,date,total_amount,
  share_amount,remaining_debt}]`, `grand_total_debt` (formatted strings).
- `transaction_card_numbers_api`: `{card_numbers: [...]}` distinct, newest
  first.

## 10. Templates and frontend

| Template | Purpose |
|---|---|
| `base.html` | RTL shell, dark theme, sidebar, live Jalali clock, messages |
| `apartment/home.html` | Staff dashboard cards / resident rules |
| `apartment/rules_list.html` | Building rules + fund card (env-driven) |
| `apartment/login.html` | Standalone login page |
| `apartment/unit_list.html` | Unit cards/table, delete confirm |
| `apartment/unit_create.html`, `unit_update.html` | Unit forms |
| `apartment/transaction_list.html` | Filterable payment table |
| `apartment/transaction_create.html` | Debt picker, amount, card, date/time, receipt, SMS |
| `apartment/transaction_edit.html` | Edit payment + receipt preview |
| `apartment/transaction_allocation.html` | Link legacy payments to debts |
| `apartment/expense_list.html` | Expense table + attachment links |
| `apartment/expense_create.html`, `expense_edit.html` | Expense form, split options, per-unit member inputs |
| `apartment/expense_distribution.html` | Per-unit share breakdown |
| `apartment/expense_confirm_delete.html` | Delete confirmation |
| `apartment/monthly_charge_list.html` | Charges table + delete |
| `apartment/create_monthly_charges.html` | Year/month/amount form |
| `apartment/unpaid_report.html` | Matrix of unpaid cells; AJAX detail modal |
| `apartment/password_change.html`, `password_change_done.html` | Auth UI |

Frontend behavior:

- `base.html` opens/closes the RTL sidebar and updates the Jalali date/clock
  every second using `Intl.DateTimeFormat('fa-IR', {calendar:'persian'})`.
- `transaction_create.html` calls `/transaction-debts/` when a unit is chosen,
  filters open debts, fills card-number suggestions, and injects the debt id.
- `transaction_list.html` uses the Persian datepicker and submits Jalali
  dates; the server converts them.
- `money.js`, `unit.js`, `transaction-filter.js` contain formatting and
  AJAX helpers.
- `persian-timepicker/` is a small custom 24-hour picker used by the admin
  widget and transaction forms.

## 11. Static assets

| Path | Content | License |
|---|---|---|
| `css/bootstrap.min.css`, `js/bootstrap.bundle.min.js` | Bootstrap 5 | MIT |
| `css/fontawesome.min.css`, `webfonts/` | Font Awesome Free 5.15.4 | CC BY 4.0 / OFL / MIT |
| `js/jquery.min.js` | jQuery | MIT |
| `js/persian-date.min.js`, `js/persian-datepicker.min.js`, CSS | Persian datepicker | see upstream |
| `persian-timepicker/` | Custom time picker + Vazirmatn fonts | see upstream font license |
| `js/jalali.js`, `jalali2.js`, `money.js`, `unit.js`, `unit1.js`, `transaction-filter.js` | App helpers | project |

The previous bundled **Font Awesome Pro** files were removed because they are
commercial; the free distribution is used instead. Run `collectstatic` in
production.

## 12. Django admin

`apartment/admin.py` registers:

- **Unit**: list number/name/type/mobile/area, filter by type, search by
  number/name/mobile.
- **Transaction**: list unit/type/amount/date, filter by type/date, search by
  unit number/card, Persian time widget.

Use the admin for bulk data entry and to link `Unit.user`. BuildingExpense,
UnitExpenseShare and UnitMonthlyCharge are not registered; they are managed
through the app UI (or the shell). This can be extended later.

## 13. Configuration reference

Settings are environment variables, optionally loaded from `.env` in the
project root. See `.env.example`.

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | required when `DEBUG=False` | secret key |
| `DJANGO_DEBUG` | `False` | debug mode; never true in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | comma-separated hosts |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | empty | full HTTPS origins |
| `DJANGO_DB_PATH` | `<project>/db.sqlite3` | SQLite file |
| `DJANGO_DB_TIMEOUT` | `20` | SQLite lock timeout (seconds) |
| `DJANGO_LANGUAGE_CODE` | `fa-ir` | Django language |
| `DJANGO_TIME_ZONE` | `Asia/Tehran` | Django timezone |
| `DJANGO_SESSION_COOKIE_AGE` | `900` | idle session seconds |
| `DJANGO_SESSION_EXPIRE_AT_BROWSER_CLOSE` | `True` | close browser = logout |
| `DJANGO_SECURE_SSL_REDIRECT` | `False` | force HTTPS at Django level |
| `DJANGO_SESSION_COOKIE_SECURE` | `False` | HTTPS-only session cookie |
| `DJANGO_CSRF_COOKIE_SECURE` | `False` | HTTPS-only CSRF cookie |
| `DJANGO_SECURE_HSTS_SECONDS` | `0` | HSTS max-age |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | `False` | HSTS subdomains |
| `DJANGO_SECURE_HSTS_PRELOAD` | `False` | HSTS preload |
| `DJANGO_LOG_LEVEL` | `INFO` | console log level |
| `BUILDING_NAME` | `ساختمان من` | header + rules title |
| `BUILDING_CARD_NUMBER` | empty | card on rules page |
| `BUILDING_CARD_OWNER` | empty | card owner |

Production hardening in `settings.py` when `DEBUG=False`: nosniff, DENY
frames, same-origin referrer, proxy SSL header, optional HSTS/secure cookies.

## 14. Database migrations

22 migrations in `apartment/migrations/`:

- `0001`–`0003`: initial Unit and Transaction.
- `0004`–`0007`: BuildingExpense, attachment, time, split method.
- `0008`: link a user to a unit.
- `0009`: transaction tracking code.
- `0010`–`0012`: monthly charge model and charge start date.
- `0013`–`0016`: expense type/title cleanup, transaction options.
- `0017`–`0018`: expense-share restructure and `members_count`.
- `0019`–`0022`: final expense type/title choices.

Never edit applied migrations on a live database; add a new migration.

## 15. Tests

Run:

```bash
python manage.py test apartment
```

Current suite: **20 tests**, all passing.

| Class | Focus |
|---|---|
| `BaseApartmentTestCase` | shared fixtures |
| `CardNumbersApiTests` | auth, 400/404, distinct order, cross-unit isolation |
| `TransactionDebtsApiTests` | building-expense debt math |
| `MonthlyChargeDebtsApiTests` | monthly-charge debt math |
| `ExpenseTitleTests` | 7 title options, validation, legacy titles |
| `TransactionCreateTemplateTests` | card input is free text + datalist |
| `TransactionCreatePostTests` | new card saved, charge payment accepted |
| `AccessControlTests` | staff pages blocked, card API ownership, protected media |

Tests use an in-memory SQLite database. No production data is touched.

## 16. Local development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# set DJANGO_SECRET_KEY and DJANGO_DEBUG=True

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Useful commands:

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic
python manage.py reset_data --yes
python manage.py dumpdata apartment --indent 2 > apartment-data.json
```

## 17. Production deployment

Architecture:

```text
Internet → Nginx :443 (TLS) → Gunicorn 127.0.0.1:8000 → Django → SQLite
                    │
                    └── /static/ served directly from staticfiles/
```

Quick install (Ubuntu 24.04):

```bash
curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
sudo bash install.sh
```

What the script does:

1. installs Python, venv, Git, Nginx, SQLite, UFW, certbot;
2. creates the `apartment` system user and `/opt/apartment-management`;
3. clones the repository and installs `requirements.txt` in a venv;
4. generates `.env` with a random secret and prompts for domain/admin/branding;
5. runs `migrate`, `collectstatic`, `createsuperuser`;
6. installs and starts the `apartment.service` systemd unit (Gunicorn);
7. writes the Nginx site, enables it, tests and reloads Nginx;
8. opens SSH/Nginx in UFW;
9. optionally obtains a Let's Encrypt certificate and enables secure cookies +
   HSTS.

Full manual procedure, DNS setup, updates and backup:
[docs/en/INSTALL_UBUNTU.md](INSTALL_UBUNTU.md).

## 18. Operations: updates, backup, restore

### Update

```bash
sudo -u apartment git -C /opt/apartment-management/app pull --ff-only
sudo -u apartment /opt/apartment-management/venv/bin/pip install -r /opt/apartment-management/app/requirements.txt
cd /opt/apartment-management/app
sudo -u apartment /opt/apartment-management/venv/bin/python manage.py migrate
sudo -u apartment /opt/apartment-management/venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart apartment
```

Or re-run the installer (it pulls and reapplies migrations; existing `.env`
is preserved unless `RECONFIGURE=1`).

### Backup

```bash
sudo bash deploy/backup.sh              # /var/backups/apartment-management
```

Contains a consistent SQLite snapshot, `media/` and `.env` in a mode-600
archive, pruned after 14 days. Encrypt before copying off-site:

```bash
openssl enc -aes-256-cbc -pbkdf2 -in apartment-*.tar.gz -out backup.enc
```

Suggested cron (root):

```cron
15 2 * * * /opt/apartment-management/app/deploy/backup.sh >/var/log/apartment-backup.log 2>&1
```

### Restore

```bash
sudo bash deploy/restore.sh /var/backups/apartment-management/apartment-YYYYmmdd-HHMMSS.tar.gz
```

The script stops the service, saves the current state to
`/opt/apartment-management/rollback-<timestamp>`, restores the files, runs
migrations, fixes ownership and starts the service.

### Logs

```bash
journalctl -u apartment -f
tail -f /var/log/nginx/apartment.access.log
tail -f /var/log/nginx/apartment.error.log
```

## 19. Security and privacy

### Already implemented

- Secrets in `.env` (mode 600), never in Git; `DEBUG=False` in production.
- `.gitignore` excludes `db.sqlite3`, `media/`, `.env`, backups and logs.
- Uploaded receipts/attachments are served by `protected_media` with login,
  path-traversal protection and ownership checks; `Cache-Control: private`.
- Role isolation at query level; staff pages use `staff_member_required`.
- CSRF protection on all POST forms; session cookies HttpOnly + SameSite=Lax.
- 15-minute idle logout and logout on browser close.
- Password validators enabled.
- Security headers: nosniff, X-Frame-Options DENY, referrer policy; optional
  HSTS and secure cookies.
- UFW + Nginx + TLS (Let's Encrypt) in the automated installer.
- Public repository is sanitized: no client database, media, card numbers,
  names or secrets.
- `reset_data` for repeatable privacy wipes.

### Residual risks / recommendations

- **SQLite** is fine for one building but does not scale to many concurrent
  writers. Migrate to PostgreSQL for larger deployments (see roadmap).
- No rate limiting / brute-force lockout. Add Nginx `limit_req` or fail2ban.
- No 2FA for admins.
- No audit trail of edits/deletions. Consider `django-simple-history`.
- Backups are unencrypted by default; encrypt before off-site storage.
- Receipts are streamed by Gunicorn; for very large files use Nginx
  `X-Accel-Redirect` after the same permission check.
- Media is served only to authenticated users, but any authenticated user can
  view building-expense attachments. Adjust `protected_media` if invoices are
  staff-only.
- Run `pip install -r requirements.txt` and OS updates regularly; review
  Django security releases.
- Keep the server clock and `Asia/Tehran` timezone correct.

### Data wipe checklist before handing over a server

1. `sudo bash deploy/backup.sh` (if data is still needed privately).
2. `python manage.py reset_data --yes` (or `--keep-users`).
3. Remove backups from the server (`/var/backups/apartment-management`) and
   any `.env` copies.
4. Rotate `DJANGO_SECRET_KEY` if the server changes hands.
5. Check `media/` is empty and `db.sqlite3` contains no rows.
6. Clear Nginx/browser caches if receipts were cached historically.

## 20. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `502 Bad Gateway` | Gunicorn down or wrong port: `systemctl status apartment`, `journalctl -u apartment -n 100` |
| `400 Bad Request` | `ALLOWED_HOSTS` missing the domain; update `.env`, restart |
| `CSRF verification failed` | `DJANGO_CSRF_TRUSTED_ORIGINS` missing `https://domain`; proxy headers |
| Static files 404 | run `collectstatic`; check Nginx `alias` path and permissions |
| `attempt to write a readonly database` | DB/file ownership; `chown apartment:apartment db.sqlite3` |
| `database is locked` | long write transaction or too many workers; increase timeout or move to PostgreSQL |
| Login redirect loop | `SESSION_COOKIE_SECURE=True` without HTTPS, or clock skew |
| Receipt 403 | logged-in account is not linked to the owning unit; link `Unit.user` |
| Receipt 404 | file missing under `media/` or path traversal attempt |
| `SSL certificate not obtained` | DNS not propagated / port 80 blocked; run certbot manually |
| `Port 8000 already in use` | another Gunicorn; `ss -lntp | grep 8000` |
| Admin password lost | `python manage.py changepassword <user>` |
| Jalali date rejected | use `YYYY/MM/DD`; Persian digits are accepted |

Useful checks:

```bash
python manage.py check --deploy
python manage.py showmigrations
sudo nginx -t
systemctl status apartment nginx
```

## 21. Known limitations and roadmap

Current limitations (documented on purpose):

- Dashboard's “total debt” compares total expenses with all payments and does
  not use `debt_calculator`; monthly charges are not included in that card.
- `unit_list_view` shows an approximate equal-share debt, not the exact
  split-method debt.
- Rounding of shares can leave a few Rial difference from the total.
- No pagination on long transaction/expense lists.
- No database indexes beyond unique constraints.
- No soft delete or audit log.
- No REST API authentication (APIs rely on session cookies).
- Single building per installation.
- SQLite only.
- Minimal test coverage of UI flows.

Suggested roadmap, in priority order:

1. **PostgreSQL** support via `DATABASE_URL`; add `psycopg`.
2. **Audit log** (`django-simple-history`) for payments, expenses and units.
3. **Exact debt on dashboard** using `calculate_unit_debts`; remove duplicate
   calculation logic from `unit_list_view`.
4. **Pagination + indexes** for transaction/expense lists.
5. **REST API** (Django REST Framework) for a mobile app, with token/JWT auth.
6. **Per-unit notifications** (email/SMS) for new charges and unpaid debts.
7. **Soft delete** for financial records; refund/credit handling for edits.
8. **2FA** for staff, login rate limiting, fail2ban recipe.
9. **Docker Compose** (Django + Postgres + Nginx) for reproducible deploys.
10. **i18n**: extract strings, add English UI.
11. **Reports**: CSV/PDF export, per-year summary, charts.
12. **Media**: thumbnails, optional object storage, Nginx X-Accel-Redirect.

## 22. Contributing and license

1. Fork the repository and create a feature branch.
2. Follow the existing style (PEP 8, Persian verbose names, function views).
3. Add/adjust tests: `python manage.py test apartment`.
4. Run `python manage.py check` and `python manage.py makemigrations --check`.
5. Open a pull request describing the change and any data migration.

Do not commit databases, uploads, `.env` files, real names, phone numbers,
card numbers or receipts.

License: MIT © 2026 HadiJad (see `LICENSE`). Third-party frontend assets keep
their own licenses.
