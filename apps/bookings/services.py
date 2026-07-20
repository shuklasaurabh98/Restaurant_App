"""Booking service layer."""

from django.db import transaction
from django.urls import reverse

from apps.notifications.services import NotificationService

from .models import Booking


class BookingService:
    @classmethod
    @transaction.atomic
    def create_booking(cls, *, cleaned_data: dict, user=None) -> Booking:
        booking = Booking.objects.create(
            booking_number=Booking.generate_booking_number(),
            user=user if user and user.is_authenticated else None,
            customer_name=cleaned_data["customer_name"],
            email=cleaned_data["email"],
            phone=cleaned_data["phone"],
            guests=cleaned_data["guests"],
            booking_date=cleaned_data["booking_date"],
            booking_time=cleaned_data["booking_time"],
            table_type=cleaned_data["table_type"],
            occasion=cleaned_data["occasion"],
            special_request=cleaned_data.get("special_request", ""),
            status=Booking.Status.PENDING,
        )
        if user and user.is_authenticated:
            NotificationService.notify(
                user=user,
                title="Table booking received",
                message=(
                    f"We received booking {booking.booking_number} for "
                    f"{booking.guests} guest(s) on {booking.booking_date} "
                    f"at {booking.time_slot_label}. Status: Pending confirmation."
                ),
                link=reverse(
                    "bookings:detail",
                    kwargs={"booking_number": booking.booking_number},
                ),
                notification_type="system",
            )
        return booking

    @classmethod
    @transaction.atomic
    def update_status(cls, booking: Booking, status: str) -> Booking:
        booking.status = status
        booking.save(update_fields=["status", "updated_at"])
        if booking.user_id:
            messages = {
                Booking.Status.APPROVED: "Your table booking has been approved. See you soon!",
                Booking.Status.REJECTED: "Sorry — we could not confirm this booking. Please try another slot.",
                Booking.Status.RESCHEDULED: "Your booking was rescheduled. Please check the details.",
                Booking.Status.CANCELLED: "Your table booking was cancelled.",
                Booking.Status.COMPLETED: "Thanks for dining with us!",
            }
            NotificationService.notify(
                user=booking.user,
                title=booking.get_status_display(),
                message=messages.get(
                    status,
                    f"Booking {booking.booking_number} is now {booking.get_status_display()}.",
                ),
                link=reverse(
                    "bookings:detail",
                    kwargs={"booking_number": booking.booking_number},
                ),
                notification_type="system",
            )
        return booking
