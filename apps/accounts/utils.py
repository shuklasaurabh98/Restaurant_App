"""Account utility helpers."""

from django.contrib.auth import get_user_model

User = get_user_model()


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def user_has_verified_email(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    return bool(getattr(user, "email_verified", False) or user.is_superuser)
