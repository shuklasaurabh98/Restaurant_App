"""Service layer for account operations."""

from django.contrib.auth import get_user_model
from django.db import transaction

User = get_user_model()


class UserRegistrationService:
    """Handles user registration business logic."""

    @staticmethod
    @transaction.atomic
    def register(*, email: str, password: str, **extra_fields) -> User:
        email = email.lower().strip()
        user = User.objects.create_user(
            email=email,
            password=password,
            **extra_fields,
        )
        return user


class ProfileService:
    """Handles profile and address updates."""

    @staticmethod
    @transaction.atomic
    def update_profile(user: User, cleaned_data: dict, files=None) -> User:
        for field in ("first_name", "last_name", "phone"):
            if field in cleaned_data:
                setattr(user, field, cleaned_data[field])
        if files and "avatar" in files:
            user.avatar = files["avatar"]
        elif cleaned_data.get("avatar") is False:
            user.avatar = None
        user.save()
        return user
