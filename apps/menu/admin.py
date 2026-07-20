"""Menu admin."""

from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Food, Review, WishlistItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order", "is_active", "food_count")
    list_editable = ("sort_order", "is_active")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Items")
    def food_count(self, obj):
        return obj.foods.count()


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "discount",
        "diet_type",
        "is_available",
        "is_popular",
        "thumb",
    )
    list_filter = ("category", "diet_type", "is_available", "is_popular", "is_featured")
    search_fields = ("name", "description", "tags")
    list_editable = ("price", "discount", "is_available")
    prepopulated_fields = {"slug": ("name",)}
    list_select_related = ("category",)

    @admin.display(description="Image")
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;border-radius:6px;" />', obj.image.url)
        return "—"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("food", "user", "rating", "is_approved", "created_at")
    list_filter = ("is_approved", "rating")
    search_fields = ("food__name", "user__email", "comment")
    list_editable = ("is_approved",)


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("user", "food", "created_at")
    search_fields = ("user__email", "food__name")
