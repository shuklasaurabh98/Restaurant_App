"""Django signals for the accounts app."""

import logging

from allauth.account.signals import email_confirmed
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(email_confirmed)
def mark_email_verified(request, email_address, **kwargs):
    """Sync custom email_verified flag when allauth confirms an email."""
    user = email_address.user
    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        logger.info("Email verified for user_id=%s", user.pk)
