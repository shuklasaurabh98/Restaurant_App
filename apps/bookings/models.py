"""Table booking models."""

import uuid
from datetime import time

from django.conf import settings
from django.db import models
from django.urls import reverse


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        RESCHEDULED = "rescheduled", "Rescheduled"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    class TableType(models.TextChoices):
        STANDARD = "standard", "Standard"
        WINDOW = "window", "Window Seat"
        BOOTH = "booth", "Booth"
        PRIVATE = "private", "Private Dining"
        OUTDOOR = "outdoor", "Outdoor / Terrace"
        BAR = "bar", "Chef's Counter / Bar"

    class Occasion(models.TextChoices):
        NONE = "none", "No special occasion"
        BIRTHDAY = "birthday", "Birthday"
        ANNIVERSARY = "anniversary", "Anniversary"
        BUSINESS = "business", "Business meal"
        DATE = "date", "Date night"
        FAMILY = "family", "Family gathering"
        OTHER = "other", "Other"

    # Lunch / dinner style slots commonly used by restaurants
    TIME_SLOTS = [
        (time(11, 0), "11:00 AM"),
        (time(11, 30), "11:30 AM"),
        (time(12, 0), "12:00 PM"),
        (time(12, 30), "12:30 PM"),
        (time(13, 0), "1:00 PM"),
        (time(13, 30), "1:30 PM"),
        (time(14, 0), "2:00 PM"),
        (time(18, 0), "6:00 PM"),
        (time(18, 30), "6:30 PM"),
        (time(19, 0), "7:00 PM"),
        (time(19, 30), "7:30 PM"),
        (time(20, 0), "8:00 PM"),
        (time(20, 30), "8:30 PM"),
        (time(21, 0), "9:00 PM"),
        (time(21, 30), "9:30 PM"),
        (time(22, 0), "10:00 PM"),
    ]

    booking_number = models.CharField(max_length=20, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
    )
    customer_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    guests = models.PositiveIntegerField(default=2, verbose_name="No. of persons")
    booking_date = models.DateField()
    booking_time = models.TimeField()
    table_type = models.CharField(
        max_length=20,
        choices=TableType.choices,
        default=TableType.STANDARD,
    )
    occasion = models.CharField(
        max_length=20,
        choices=Occasion.choices,
        default=Occasion.NONE,
    )
    special_request = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-booking_date", "-booking_time"]

    def __str__(self):
        return f"{self.booking_number} — {self.customer_name}"

    @staticmethod
    def generate_booking_number() -> str:
        return f"BK{uuid.uuid4().hex[:8].upper()}"

    def get_absolute_url(self):
        return reverse("bookings:detail", kwargs={"booking_number": self.booking_number})

    @property
    def time_slot_label(self) -> str:
        for slot_time, label in self.TIME_SLOTS:
            if self.booking_time == slot_time:
                return label
        return self.booking_time.strftime("%I:%M %p")


class DiningTable(models.Model):
    """Physical table for QR dine-in ordering."""

    number = models.CharField(max_length=20, unique=True)
    seats = models.PositiveIntegerField(default=4)
    qr_token = models.CharField(max_length=40, unique=True, db_index=True)
    branch = models.ForeignKey(
        "home.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tables",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"Table {self.number}"

    def save(self, *args, **kwargs):
        if not self.qr_token:
            self.qr_token = uuid.uuid4().hex[:16].upper()
        super().save(*args, **kwargs)

    def get_order_url_path(self) -> str:
        return f"/t/{self.qr_token}/"
