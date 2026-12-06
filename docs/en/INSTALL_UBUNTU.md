# Ubuntu Server Installation and Operations Guide

Target OS: **Ubuntu 24.04 LTS** (Python 3.12+).
Tested architecture: Nginx → Gunicorn → Django → SQLite.

> The automated installer is the recommended path. A full manual procedure is
> included for audits, custom layouts and learning.

---

## 1. Requirements

| Item | Minimum | Recommended |
|---|---|---|
| OS | Ubuntu 24.04 LTS | Ubuntu 24.04 LTS |
| CPU | 1 vCPU | 2 vCPU |
| RAM | 1 GB | 2 GB |
| Disk | 5 GB | 20 GB + backups |
| Access | root/sudo, SSH | SSH key, non-root sudo user |
| Network | outbound HTTPS (PyPI, Let's Encrypt) | + domain name |

Open inbound ports **22 (SSH), 80 and 443** in your provider firewall.
Do not expose port 8000 publicly; Gunicorn binds to `127.0.0.1`.

## 2. DNS

Create an `A` record (and `AAAA` if you have IPv6):

```text
example.com      A    203.0.113.10
www.example.com  A    203.0.113.10
```

Wait for propagation:

```bash
dig +short example.com
```

HTTPS issuance will fail until the domain resolves to the server.

## 3. Automated installation (recommended)

On the server:

```bash
curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
sudo bash install.sh
```

Prompts:

- **Domain name** – leave empty to use the server IP over HTTP (not
  recommended for production).
- **Admin username / email / password** – password is generated if left empty
  and printed once at the end.
- **Building name** – shown in the header and rules page.
- **Fund card number / owner** – optional, shown on the rules page.

Fully non-interactive example:

```bash
sudo DOMAIN=example.com \
     ADMIN_EMAIL=admin@example.com \
     ADMIN_PASSWORD='ChangeMe-123!' \
     ADMIN_USERNAME=admin \
     BUILDING_NAME='My Building' \
     BUILDING_CARD_NUMBER='0000000000000000' \
     BUILDING_CARD_OWNER='Building Fund' \
     bash install.sh
```

Useful installer variables:

| Variable | Default | Purpose |
|---|---|---|
| `APP_DIR` | `/opt/apartment-management` | install root |
| `APP_USER` | `apartment` | system user |
| `PORT` | `8000` | local Gunicorn port |
| `BRANCH` | `main` | Git branch |
| `REPO_URL` | this GitHub repo | source |
| `ENABLE_UFW` | `1` | configure firewall |
| `RECONFIGURE` | `0` | set `1` to rewrite `.env` |
| `USE_LOCAL_SOURCE` | `0` | `1` = copy the current checkout instead of cloning |
| `SKIP_APT` | `0` | `1` = skip apt install |

After success the script prints the URL, admin URL, app directory and (if
generated) the admin password.

### What the installer does

1. `apt-get install` Python, venv, pip, Git, Nginx, SQLite, UFW, certbot,
   OpenSSL, rsync.
2. Creates the `apartment` system user.
3. Clones the repo into `/opt/apartment-management/app` (or updates it).
4. Creates `/opt/apartment-management/venv` and installs `requirements.txt`.
5. Writes `/opt/apartment-management/app/.env` (mode 600, random secret).
6. Runs `migrate`, `collectstatic` and `createsuperuser`.
7. Installs `/etc/systemd/system/apartment.service` and starts it.
8. Writes `/etc/nginx/sites-available/apartment-management`.
9. Enables UFW rules for OpenSSH and Nginx.
10. Requests a Let's Encrypt certificate when a domain and email are provided,
    then enables secure cookies and HSTS.

## 4. Manual installation

### 4.1 Base packages and user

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

### 4.2 Source code

```bash
sudo -u apartment git clone https://github.com/HadiJad/apartment-management.git \
    /opt/apartment-management/app
```

### 4.3 Python environment

```bash
sudo -u apartment python3 -m venv /opt/apartment-management/venv
sudo -u apartment /opt/apartment-management/venv/bin/pip install --upgrade pip wheel
sudo -u apartment /opt/apartment-management/venv/bin/pip install \
    -r /opt/apartment-management/app/requirements.txt
```

### 4.4 Configuration

```bash
cd /opt/apartment-management/app
sudo -u apartment cp .env.example .env
sudo -u apartment nano .env
```

Minimum production values:

```dotenv
DJANGO_SECRET_KEY=<output of: python3 -c "import secrets; print(secrets.token_urlsafe(64))">
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=example.com,www.example.com,203.0.113.10
DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
BUILDING_NAME=My Building
BUILDING_CARD_NUMBER=
BUILDING_CARD_OWNER=
```

Then:

```bash
sudo chown apartment:apartment .env
sudo chmod 600 .env
sudo -u apartment mkdir -p media
sudo chmod 750 media
```

### 4.5 Database, static files, admin

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/python manage.py migrate --noinput
sudo -u apartment ../venv/bin/python manage.py collectstatic --noinput
sudo -u apartment ../venv/bin/python manage.py createsuperuser
sudo chmod 600 db.sqlite3
```

### 4.6 Test Gunicorn manually

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/gunicorn \
    --bind 127.0.0.1:8000 \
    Project_apartment_management.wsgi:application
```

Visit `http://127.0.0.1:8000` from an SSH tunnel, then stop with `Ctrl+C`.

### 4.7 systemd service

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

### 4.8 Nginx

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

Nginx serves `/static/` directly and proxies everything else, including
`/media/`, to Django. Do **not** add a public `/media/` alias: receipts must
remain protected.

### 4.9 HTTPS

```bash
sudo certbot --nginx -d example.com -d www.example.com --redirect
```

After HTTPS works, edit `.env`:

```dotenv
DJANGO_SESSION_COOKIE_SECURE=True
DJANGO_CSRF_COOKIE_SECURE=True
DJANGO_SECURE_HSTS_SECONDS=31536000
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=True
```

Restart:

```bash
sudo systemctl restart apartment
sudo systemctl reload nginx
```

Certbot installs an automatic renewal timer; verify with
`systemctl list-timers | grep certbot`.

### 4.10 Firewall

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable
sudo ufw status
```

If SSH uses a non-standard port, allow it **before** enabling UFW.

## 5. Post-install configuration

1. Log in to `/admin/`, create units with correct area and family count.
2. Set each unit's **charge start date** and **monthly charge**.
3. Create resident users (`/admin/auth/user/`) and link each to its unit.
   Staff users need **Staff status**; superusers need **Superuser status**.
4. Open `/units/`, `/expenses/`, `/monthly-charges/` and verify the UI.
5. Upload a test receipt from a resident account and confirm:
   - the owner can open it;
   - another resident gets 403;
   - anonymous users are redirected to login.
6. Change the generated admin password.

## 6. Updating

```bash
cd /opt/apartment-management/app
sudo -u apartment git pull --ff-only
sudo -u apartment ../venv/bin/pip install -r requirements.txt
sudo -u apartment ../venv/bin/python manage.py migrate
sudo -u apartment ../venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart apartment
```

Take a backup before updating. If a release changes `.env` variables, update
your `.env` manually (the file is never overwritten by a pull).

Rollback:

```bash
cd /opt/apartment-management/app
sudo -u apartment git log --oneline -5
sudo -u apartment git checkout <previous-commit>
sudo -u apartment ../venv/bin/python manage.py migrate
sudo systemctl restart apartment
```

## 7. Backup and restore

```bash
sudo bash /opt/apartment-management/app/deploy/backup.sh
sudo bash /opt/apartment-management/app/deploy/restore.sh \
    /var/backups/apartment-management/apartment-YYYYmmdd-HHMMSS.tar.gz
```

The backup archive contains the SQLite snapshot, `media/` and `.env`. It is
mode `600` and pruned after 14 days. Encrypt before copying off-site:

```bash
openssl enc -aes-256-cbc -pbkdf2 -in backup.tar.gz -out backup.tar.gz.enc
```

Test restores periodically on a staging copy.

## 8. Data wipe (hand-over / new building)

```bash
cd /opt/apartment-management/app
sudo -u apartment ../venv/bin/python manage.py reset_data --yes
```

Add `--keep-users` to keep accounts, `--keep-media` to keep files, or
`--no-vacuum` to skip SQLite compaction. The command keeps the schema.

Then remove backups and rotate the secret:

```bash
sudo rm -f /var/backups/apartment-management/apartment-*.tar.gz
sudo -u apartment sed -i "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')|" .env
sudo systemctl restart apartment
```

## 9. Troubleshooting

| Symptom | Fix |
|---|---|
| 502 Bad Gateway | `systemctl status apartment`; `journalctl -u apartment -n 100` |
| 400 Bad Request | add domain to `DJANGO_ALLOWED_HOSTS`, restart |
| CSRF failure | add `https://domain` to `DJANGO_CSRF_TRUSTED_ORIGINS` |
| Static 404 | `collectstatic`; check Nginx alias and `namei -l /opt/.../staticfiles` |
| Permission denied on DB | `chown apartment:apartment db.sqlite3 && chmod 600 db.sqlite3` |
| database is locked | reduce workers, raise `DJANGO_DB_TIMEOUT`, or move to PostgreSQL |
| Login loop | disable `*_COOKIE_SECURE` until HTTPS works; check clock |
| Receipt 403 | link the logged-in user to the owning unit in admin |
| Certbot 403 | DNS points elsewhere or port 80 blocked |
| Service won't start | run the `ExecStart` command manually as `apartment` |

## 10. Security checklist

- [ ] `DJANGO_DEBUG=False`
- [ ] unique `DJANGO_SECRET_KEY`, `.env` mode 600
- [ ] `ALLOWED_HOSTS` limited to real hosts
- [ ] HTTPS active, HTTP redirects to HTTPS
- [ ] secure cookies + HSTS enabled after TLS
- [ ] UFW active; only 22/80/443 open
- [ ] SSH key login; password login disabled if possible
- [ ] database mode 600; `media/` mode 750
- [ ] no `db.sqlite3`, `media/`, `.env` or backups in Git
- [ ] admin password stored in a password manager
- [ ] backups encrypted and tested
- [ ] Ubuntu and Python packages updated monthly
- [ ] `python manage.py check --deploy` reviewed
- [ ] fail2ban or Nginx rate limiting considered for `/login/` and `/admin/`

## 11. Uninstall

```bash
sudo systemctl disable --now apartment
sudo rm -f /etc/systemd/system/apartment.service
sudo rm -f /etc/nginx/sites-enabled/apartment-management \
           /etc/nginx/sites-available/apartment-management
sudo nginx -t && sudo systemctl reload nginx
sudo rm -rf /opt/apartment-management
sudo userdel -r apartment 2>/dev/null || true
```

Remove the certificate with `sudo certbot delete --cert-name example.com` if
no longer needed.
