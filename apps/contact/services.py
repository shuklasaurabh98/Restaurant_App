"""Contact enquiry service — save + emails."""

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from .models import ContactMessage


class ContactService:
    @classmethod
    @transaction.atomic
    def submit(cls, cleaned_data: dict) -> ContactMessage:
        message = ContactMessage.objects.create(**cleaned_data)
        cls._email_admin(message)
        cls._email_customer(message)
        return message

    @staticmethod
    def _email_admin(message: ContactMessage) -> None:
        admin_to = getattr(settings, "SITE_EMAIL", "") or settings.DEFAULT_FROM_EMAIL
        body = (
            f"New contact enquiry from {message.name}\n"
            f"Email: {message.email}\n"
            f"Phone: {message.phone or '—'}\n"
            f"Type: {message.get_inquiry_type_display()}\n"
            f"Subject: {message.subject}\n\n"
            f"{message.message}\n"
        )
        send_mail(
            subject=f"[Contact] {message.subject}",
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_to],
            fail_silently=True,
        )

    @staticmethod
    def _email_customer(message: ContactMessage) -> None:
        site = getattr(settings, "SITE_NAME", "Restaurant")
        body = (
            f"Hi {message.name},\n\n"
            f"Thanks for contacting {site}. We received your message "
            f"about “{message.subject}” and will get back to you soon.\n\n"
            f"Our hours: {getattr(settings, 'SITE_HOURS', '')}\n"
            f"Phone: {getattr(settings, 'SITE_PHONE', '')}\n\n"
            f"— {site} team\n"
        )
        send_mail(
            subject=f"We got your message — {site}",
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[message.email],
            fail_silently=True,
        )
