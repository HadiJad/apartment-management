# Security Policy

## Supported versions

Only the latest `main` branch is supported with security fixes.

## Reporting a vulnerability

Please **do not** open a public issue for security problems that could expose
personal data (names, phone numbers, card numbers, receipts) or allow
unauthorized access.

Use GitHub's private vulnerability reporting:

1. Open the repository on GitHub.
2. Go to **Security → Advisories → Report a vulnerability**.

Include:

- affected version/commit;
- steps to reproduce;
- impact (what data or action is exposed);
- a suggested fix, if you have one.

You can expect an initial response within a few days.

## Scope reminders

This project handles private client data. When reporting or sharing logs:

- remove names, mobiles, card numbers, tracking codes and receipt images;
- never attach a real `db.sqlite3`, `media/` archive or `.env` file;
- use the test fixtures or synthetic data instead.

## Deployment responsibility

The repository ships secure defaults, but the operator is responsible for:

- HTTPS and a correct reverse-proxy configuration;
- keeping `DJANGO_DEBUG=False` and protecting `.env`;
- OS/package updates and encrypted, tested backups;
- running `python manage.py reset_data --yes` before handing over a server.

See `docs/en/PROJECT_DOCUMENTATION.md` (section 19) for the full checklist.
