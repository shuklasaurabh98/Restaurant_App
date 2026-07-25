from django.contrib import admin

from .models import Coupon, FlashDeal, Order, OrderItem, OrderStatusHistory
from .services import OrderService


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("food", "food_name", "unit_price", "quantity", "line_total")


class OrderStatusInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ("status", "message", "created_at")


@admin.register(FlashDeal)
class FlashDealAdmin(admin.ModelAdmin):
    list_display = ("title", "percent_off", "starts_at", "ends_at", "is_active")
    list_filter = ("is_active",)
    filter_horizontal = ("foods",)
    search_fields = ("title", "description")


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "percent_off",
        "amount_off",
        "min_order_amount",
        "is_active",
        "valid_until",
    )
    list_filter = ("is_active",)
    search_fields = ("code", "description")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "user",
        "status",
        "fulfillment_type",
        "total",
        "payment_method",
        "payment_status",
        "placed_at",
    )
    list_filter = (
        "status",
        "fulfillment_type",
        "payment_method",
        "payment_status",
        "placed_at",
    )
    search_fields = (
        "order_number",
        "customer_name",
        "customer_phone",
        "customer_email",
        "user__email",
        "coupon_code",
        "razorpay_order_id",
        "razorpay_payment_id",
    )
    inlines = [OrderItemInline, OrderStatusInline]
    readonly_fields = (
        "order_number",
        "razorpay_order_id",
        "razorpay_payment_id",
        "razorpay_signature",
        "estimated_ready_at",
        "placed_at",
        "updated_at",
    )
    actions = ["mark_out_for_delivery", "mark_delivered"]

    @admin.action(description="Mark selected as Out for Delivery")
    def mark_out_for_delivery(self, request, queryset):
        for order in queryset:
            OrderService.update_status(order, Order.Status.OUT_FOR_DELIVERY)

    @admin.action(description="Mark selected as Delivered")
    def mark_delivered(self, request, queryset):
        for order in queryset:
            OrderService.update_status(order, Order.Status.DELIVERED)
