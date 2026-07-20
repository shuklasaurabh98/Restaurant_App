from django.contrib import admin

from .models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        "subject",
        "name",
        "email",
        "inquiry_type",
        "is_read",
        "created_at",
    )
    list_filter = ("inquiry_type", "is_read", "created_at")
    search_fields = ("name", "email", "subject", "message", "phone")
    list_editable = ("is_read",)
    readonly_fields = ("created_at",)
