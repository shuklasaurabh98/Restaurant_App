from django.contrib import admin

from .models import Booking, DiningTable
from .services import BookingService


@admin.register(DiningTable)
class DiningTableAdmin(admin.ModelAdmin):
    list_display = ("number", "seats", "qr_token", "branch", "is_active")
    list_filter = ("is_active", "branch")
    search_fields = ("number", "qr_token")
    readonly_fields = ("qr_token",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "booking_number",
        "customer_name",
        "booking_date",
        "booking_time",
        "guests",
        "table_type",
        "status",
        "phone",
    )
    list_filter = ("status", "table_type", "occasion", "booking_date")
    search_fields = ("booking_number", "customer_name", "email", "phone")
    readonly_fields = ("booking_number", "created_at", "updated_at")
    date_hierarchy = "booking_date"
    actions = ["approve_bookings", "reject_bookings", "cancel_bookings"]

    @admin.action(description="Approve selected bookings")
    def approve_bookings(self, request, queryset):
        for booking in queryset:
            BookingService.update_status(booking, Booking.Status.APPROVED)

    @admin.action(description="Reject selected bookings")
    def reject_bookings(self, request, queryset):
        for booking in queryset:
            BookingService.update_status(booking, Booking.Status.REJECTED)

    @admin.action(description="Cancel selected bookings")
    def cancel_bookings(self, request, queryset):
        for booking in queryset:
            BookingService.update_status(booking, Booking.Status.CANCELLED)
