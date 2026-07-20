# Restaurant Management System

Production-oriented Django application for restaurant operations: customer website, authentication, ordering, bookings, payments, and admin analytics.

**Current status:** Phase 1 complete (foundation & core shell).

## Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.10+ locally (Dockerfile targets 3.13) |
| Framework | Django 5.1, Django REST Framework |
| Database | PostgreSQL 14+ |
| Auth | Django + django-allauth (email, Google-ready) |
| Frontend | Bootstrap 5, custom CSS, vanilla JS |
| Deploy | Gunicorn, Nginx scaffold, Docker Compose scaffold |

## Quick start (Phase 1)

```bash
# From workspace root
cd /path/to/resturent_based_Application
python3 -m venv .venv
source .venv/bin/activate
cd restaurant_management
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set SECRET_KEY and DB_PASSWORD to match your PostgreSQL role

# PostgreSQL (example)
# CREATE ROLE restaurant_user LOGIN PASSWORD 'your-password';
# CREATE DATABASE restaurant_db OWNER restaurant_user;
# GRANT ALL ON SCHEMA public TO restaurant_user;
# ALTER ROLE restaurant_user CREATEDB;  # needed for Django tests

python manage.py migrate
python manage.py createsuperuser --email you@example.com
python manage.py runserver
```

Open http://127.0.0.1:8000/

Default Phase 1 admin (if created during setup): `admin@maisonlumiere.local`

## Project layout

```
restaurant_management/
  manage.py
  config/                 # settings, urls, wsgi/asgi, celery stub
  apps/
    accounts/             # custom User, Address, auth views
    home/                 # landing + marketing placeholders
    …                     # reserved packages for later phases
  templates/
  static/
  media/
  docs/
  Dockerfile
  docker-compose.yml
  gunicorn.conf.py
  deploy/nginx.conf
```

## Settings

| Module | Use |
|--------|-----|
| `config.settings.development` | Local (default via `manage.py`) |
| `config.settings.production` | Deploy / Gunicorn |
| `config.settings` | Alias → development |

## Tests

```bash
python manage.py test apps.accounts apps.home
```

## Documentation

- [Phase 1 guide](docs/PHASE1.md)
- [Accounts module](docs/accounts.md)
- [Home module](docs/home.md)

## Phases

1. **Foundation** (this release) — project shell, custom user, auth, base UI, home layout
2. Menu & search
3. Cart, wishlist, coupons
4. Orders & payments
5. Bookings & notifications
6. Dashboards, analytics, full API
7. Hardening & production cutover

Do not start Phase 2 until Phase 1 is explicitly approved.
