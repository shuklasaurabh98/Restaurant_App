"""In-app notifications (Zomato/Swiggy style)."""

from django.conf import settings
from django.db import models
from django.urls import reverse


class Notification(models.Model):
    class Type(models.TextChoices):
        ORDER = "order", "Order"
        SYSTEM = "system", "System"
        PROMO = "promo", "Promo"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.ORDER,
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} → {self.user}"

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=["is_read"])

    def get_absolute_url(self):
        if self.link:
            return self.link
        return reverse("notifications:list")
