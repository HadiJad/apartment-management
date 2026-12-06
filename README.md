# Apartment Management (Django)

A self-hosted, Persian (RTL) apartment/building management system for
tracking units, residents, monthly building charges, shared building
expenses, payments and unpaid debts. Amounts are in **Iranian Rial** and all
dates are displayed in the **Jalali (Persian) calendar**.

> **Privacy first:** this public repository contains **no database, no user
> accounts and no uploaded receipts**. Every copy starts empty. See
> [Data privacy](#data-privacy).

- **English documentation:** you are here
- **Persian documentation:** [README.fa.md](README.fa.md)

---

## Features

- **Units & residents** – unit number, owner/tenant/vacant, family members,
  area, mobile, bank card, linked resident account.
- **Monthly charges** – create one charge record per unit per Jalali month;
  the amount is snapshotted so later changes do not rewrite history.
- **Building expenses** – water, electricity, gas, boiler, cleaning, building
  charge and misc; optional attachment image.
- **Four split methods** – equal, by area, by number of family members
  (entered per expense), or paid directly from the building fund.
- **Payments** – each payment is linked to exactly one debt (a monthly charge
  or a unit's share of one building expense). Overpayment and duplicates are
  rejected.
- **Debt isolation** – a payment for one month/expense never settles another
  one. There is no FIFO or automatic redistribution.
- **Reports** – unpaid-status matrix per unit and per expense title, with
  date filtering; per-unit debt detail API.
- **Manual allocation** – connect legacy unlinked payments to the correct
  debt.
- **Roles** – superuser/staff manage the building; residents only see their
  own unit, payments and debts.
- **Privacy** – uploaded receipts are served by a login-protected view, never
  as public media; a one-command data wipe is included.
- **Jalali UX** – Persian date picker, 24h Persian time picker, live Persian
  clock, Persian/Arabic digit normalization.

## Tech stack

| Layer | Choice |
|---|---|
| Framework | Django 6.0 (Python 3.12+) |
| Database | SQLite (default, zero-config) |
| Server | Gunicorn + Nginx on Ubuntu 24.04 LTS |
| Dates | `jdatetime`, `python-dateutil` |
| Images | Pillow |
| Frontend | Django templates, Bootstrap 5 (RTL), Font Awesome 5 Free, jQuery, Persian date/time pickers |

## Quick start (local development)

```bash
git clone https://github.com/HadiJad/apartment-management.git
cd apartment-management

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: set DJANGO_SECRET_KEY and DJANGO_DEBUG=True

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

Generate a secret key with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Install on an Ubuntu server (recommended)

On a fresh **Ubuntu 24.04 LTS** server with a DNS record pointing to it:

```bash
curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
sudo bash install.sh
```

The installer creates a service user, a virtual environment, a `.env` file,
the database, static files, a Gunicorn systemd service, an Nginx site, a
firewall and (with a domain) a free Let's Encrypt certificate.

Non-interactive example:

```bash
sudo DOMAIN=example.com ADMIN_EMAIL=me@example.com \
     ADMIN_PASSWORD='ChangeMe-123!' BUILDING_NAME='My Building' \
     bash install.sh
```

Detailed manual steps, updates, backup and troubleshooting:
**[docs/en/INSTALL_UBUNTU.md](docs/en/INSTALL_UBUNTU.md)** ·
[فارسی](docs/fa/INSTALL_UBUNTU.md)

## Documentation

| Document | English | فارسی |
|---|---|---|
| Full project guide (architecture, data model, business rules, URLs, tests, roadmap) | [docs/en/PROJECT_DOCUMENTATION.md](docs/en/PROJECT_DOCUMENTATION.md) | [docs/fa/PROJECT_DOCUMENTATION.md](docs/fa/PROJECT_DOCUMENTATION.md) |
| Ubuntu installation & operations | [docs/en/INSTALL_UBUNTU.md](docs/en/INSTALL_UBUNTU.md) | [docs/fa/INSTALL_UBUNTU.md](docs/fa/INSTALL_UBUNTU.md) |

## First-run checklist

1. Log in at `/admin/` and open **Units** to create building units.
2. For each unit, set **charge start date** and **monthly charge** (admin or
   Django shell).
3. Create resident user accounts and link each one to its unit
   (`Unit.user`) in the admin.
4. Set **BUILDING_NAME**, **BUILDING_CARD_NUMBER** and **BUILDING_CARD_OWNER**
   in `.env` (rules page + header).
5. Create the first monthly charge from **مدیریت شارژ ماهانه** or register a
   building expense from **ثبت هزینه‌های ساختمان**.
6. Upload a test receipt and confirm it opens only for the right account.

## Data privacy

This repository is sanitized. The local `db.sqlite3`, `media/` uploads and
`.env` are ignored by Git.

To hand a server to someone else, start a new building, or sanitize a copy:

```bash
python manage.py reset_data --yes
```

This deletes units, expenses, charges, payments, sessions, admin logs and
(unless `--keep-users`) user accounts, drops the legacy
`unit_share_details` table, removes uploaded files and vacuums SQLite. The
schema stays intact. Options: `--keep-users`, `--keep-media`, `--no-vacuum`.

Always make a private backup first if the data is still needed:

```bash
sudo bash deploy/backup.sh
```

Backups contain personal data: keep them mode `600`, encrypt them before
moving them off the server, and never commit them.

## Security notes

- `.env` must be `chmod 600`; never commit it.
- `DJANGO_DEBUG=False` in production.
- Uploaded receipts are **not** publicly served; `/media/...` goes through a
  login/ownership check.
- HTTPS is enabled automatically when you install with a domain.
- Resident accounts are isolated: they cannot open staff pages or other
  units' card numbers, receipts or reports.
- Change the generated admin password after the first login.

See the security checklist in the full documentation.

## License

MIT © 2026 HadiJad. See [LICENSE](LICENSE).

Third-party assets keep their own licenses (Bootstrap MIT, Font Awesome Free
CC BY 4.0 / SIL OFL 1.1 / MIT, jQuery MIT, Persian date/time pickers).
