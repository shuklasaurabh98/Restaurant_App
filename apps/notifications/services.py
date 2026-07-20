"""Notification helpers."""

from django.contrib.auth import get_user_model

from .models import Notification

User = get_user_model()


class NotificationService:
    @staticmethod
    def notify(
        *,
        user,
        title: str,
        message: str,
        link: str = "",
        notification_type: str = Notification.Type.ORDER,
    ) -> Notification:
        return Notification.objects.create(
            user=user,
            title=title,
            message=message,
            link=link,
            notification_type=notification_type,
        )

    @staticmethod
    def unread_count(user) -> int:
        if not user.is_authenticated:
            return 0
        return Notification.objects.filter(user=user, is_read=False).count()

    @staticmethod
    def mark_all_read(user) -> int:
        return Notification.objects.filter(user=user, is_read=False).update(is_read=True)
