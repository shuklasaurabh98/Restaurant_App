# Phase 1 — Project Foundation & Core Shell

## Goals delivered

1. Django 5 project with split settings (`base` / `development` / `production`)
2. PostgreSQL database `restaurant_db` + role `restaurant_user`
3. Custom email-based `User` model and `Address` model
4. Registration, login, logout, profile, password change/reset
5. django-allauth with Google provider ready via env vars
6. Base template, Bootstrap 5, navbar, footer, dark mode
7. Premium home page layout (static marketing content)
8. Environment variables via `.env` / `.env.example`
9. Docker / Compose / Gunicorn / Nginx scaffolds
10. Initial migrations, tests, and documentation
11. Git repository initialized inside `restaurant_management/`

## Architecture decisions

### Why split settings?

Keeps secrets and security flags out of development while sharing `INSTALLED_APPS`, middleware, and `AUTH_USER_MODEL`.

### Why email as `USERNAME_FIELD`?

Restaurants and guests expect email login; phone/OTP can layer on later without changing the primary identity.

### Why service layer early?

`UserRegistrationService` isolates registration rules from views so API/OTP flows can reuse the same logic in later phases.

### Why Python 3.10 locally and 3.13 in Docker?

The host only had Python 3.10 available. Dependencies are pinned for 3.10; the Dockerfile uses `python:3.13-slim` for future production.

### Why placeholders for Menu/Order/etc.?

Nav links must not 404. `ComingSoonView` keeps UX coherent until those modules ship.

### Design direction

Luxury dark-emerald + warm gold (`Maison Lumière`), Cormorant Garamond + Outfit — avoiding generic purple-gradient and cream/terracotta AI defaults.

## Database setup

```sql
CREATE ROLE restaurant_user LOGIN PASSWORD 'strong-password';
CREATE DATABASE restaurant_db OWNER restaurant_user;
GRANT ALL PRIVILEGES ON DATABASE restaurant_db TO restaurant_user;
\c restaurant_db
GRANT ALL ON SCHEMA public TO restaurant_user;
ALTER SCHEMA public OWNER TO restaurant_user;
ALTER ROLE restaurant_user CREATEDB;  -- for Django test runner
```

Copy `.env.example` → `.env` and set `DB_*` values.

## Migration commands

```bash
source ../.venv/bin/activate   # from restaurant_management/
python manage.py makemigrations
python manage.py migrate
```

## Run locally

```bash
python manage.py runserver
```

## Testing commands

```bash
python manage.py test apps.accounts apps.home
python manage.py check
```

## Deployment scaffolds (not required for Phase 1)

```bash
# When Docker is installed:
docker compose up --build

# Gunicorn (production settings + env):
export DJANGO_SETTINGS_MODULE=config.settings.production
gunicorn -c gunicorn.conf.py config.wsgi:application
```

See `deploy/nginx.conf` for reverse-proxy scaffolding.

## Google login

Set in `.env`:

```
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
```

Without these values, email/password auth still works; the Google button appears when providers are configured.

## Acceptance checklist

- [x] Venv + requirements install on Python 3.10
- [x] Postgres connected; migrations applied
- [x] Custom User works; register/login/logout/profile
- [x] Allauth password reset templates present
- [x] Base UI + home + dark mode
- [x] `.env.example`, Docker/compose, production settings
- [x] Tests passing (14)
- [x] Docs written
- [ ] **Awaiting your explicit approval before Phase 2**

## Important paths

| Path | Purpose |
|------|---------|
| `config/settings/base.py` | Shared settings |
| `apps/accounts/models.py` | `User`, `Address` |
| `apps/home/views.py` | Home + placeholders |
| `templates/base.html` | Site chrome |
| `static/css/base.css` | Theme tokens & layout |
