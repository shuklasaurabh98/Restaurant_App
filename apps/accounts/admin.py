"""Django admin for accounts."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Address, GiftCard, LoyaltyAccount, MealSubscription, User, WalletAccount


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("email",)
    list_display = (
        "email",
        "first_name",
        "last_name",
        "phone",
        "role",
        "email_verified",
        "is_staff",
        "avatar_preview",
        "date_joined",
    )
    list_filter = ("is_staff", "is_superuser", "is_active", "email_verified", "role")
    search_fields = ("email", "first_name", "last_name", "phone", "referral_code")
    readonly_fields = ("date_joined", "last_login", "created_at", "updated_at", "avatar_preview")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Personal info"),
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "phone",
                    "avatar",
                    "avatar_preview",
                    "preferred_branch",
                    "referral_code",
                    "referred_by",
                )
            },
        ),
        (_("Status"), {"fields": ("email_verified", "role")}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2", "is_staff", "is_superuser"),
            },
        ),
    )

    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" style="height:48px;width:48px;object-fit:cover;border-radius:50%;" />',
                obj.avatar.url,
            )
        return "—"

    avatar_preview.short_description = "Avatar"


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "user",
        "label",
        "city",
        "state",
        "is_default",
        "created_at",
    )
    list_filter = ("label", "is_default", "city", "state", "country")
    search_fields = ("full_name", "phone", "line1", "city", "user__email")
    autocomplete_fields = ("user",)
    list_select_related = ("user",)


@admin.register(LoyaltyAccount)
class LoyaltyAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "points", "updated_at")
    list_filter = ("points",)
    search_fields = ("user__email", "user__first_name", "user__last_name")


@admin.register(WalletAccount)
class WalletAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "updated_at")
    search_fields = ("user__email",)


@admin.register(GiftCard)
class GiftCardAdmin(admin.ModelAdmin):
    list_display = ("code", "amount", "remaining", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("code",)


@admin.register(MealSubscription)
class MealSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "is_active", "starts_on", "next_delivery_on")
    list_filter = ("plan", "is_active")
    search_fields = ("user__email",)
