# Accounts module

## Purpose

Authentication, custom user profiles, and saved addresses.

## Structure

```
apps/accounts/
  models.py          User, Address
  admin.py           User + Address admin (avatar preview)
  views.py           Register, Login, Logout, Profile, Password change
  urls.py
  forms.py
  services.py        UserRegistrationService, ProfileService
  signals.py         Sync email_verified from allauth
  adapters.py        allauth adapters
  serializers.py     DRF stubs
  permissions.py     IsOwner
  utils.py
  tests.py
  migrations/
```

## Key model fields (`User`)

- `email` (USERNAME_FIELD, unique)
- `phone`, `avatar`, `email_verified`
- `created_at`, `updated_at`

## URLs

| Path | Name |
|------|------|
| `/accounts/register/` | `accounts:register` |
| `/accounts/login/` | `accounts:login` |
| `/accounts/logout/` | `accounts:logout` |
| `/accounts/profile/` | `accounts:profile` |
| `/accounts/profile/edit/` | `accounts:profile_edit` |
| `/accounts/password/change/` | `accounts:password_change` |
| `/accounts/password/reset/` | allauth `account_reset_password` |

## Tests

```bash
python manage.py test apps.accounts
```
