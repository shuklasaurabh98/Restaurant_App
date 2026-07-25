"""Order models."""

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.menu.models import Food


class Order(models.Model):
    class Status(models.TextChoices):
        AWAITING_PAYMENT = "awaiting_payment", "Awaiting Payment"
        PLACED = "placed", "Order Placed"
        CONFIRMED = "confirmed", "Order Confirmed"
        PREPARING = "preparing", "Preparing"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on Delivery"
        ONLINE = "online", "Online Payment"

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = "not_required", "Not Required"
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    class FulfillmentType(models.TextChoices):
        DELIVERY = "delivery", "Delivery"
        PICKUP = "pickup", "Pickup"
        DINE_IN = "dine_in", "Dine-in"

    order_number = models.CharField(max_length=20, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        null=True,
        blank=True,
    )
    branch = models.ForeignKey(
        "home.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    dining_table = models.ForeignKey(
        "bookings.DiningTable",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    table_number = models.CharField(max_length=20, blank=True)
    tip_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    refunded_at = models.DateTimeField(null=True, blank=True)
    group_order_code = models.CharField(max_length=20, blank=True, db_index=True)
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PLACED,
        db_index=True,
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD,
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_REQUIRED,
        db_index=True,
    )
    fulfillment_type = models.CharField(
        max_length=20,
        choices=FulfillmentType.choices,
        default=FulfillmentType.DELIVERY,
    )
    razorpay_order_id = models.CharField(max_length=64, blank=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=64, blank=True)
    razorpay_signature = models.CharField(max_length=128, blank=True)
    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=20)
    customer_email = models.EmailField(blank=True)
    delivery_address = models.TextField(blank=True)
    special_instructions = models.TextField(blank=True)
    coupon_code = models.CharField(max_length=40, blank=True)
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("40.00"))
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    estimated_ready_at = models.DateTimeField(null=True, blank=True)
    placed_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_paid(self) -> bool:
        return self.payment_status in (
            self.PaymentStatus.PAID,
            self.PaymentStatus.NOT_REQUIRED,
        )

    @property
    def needs_payment(self) -> bool:
        return (
            self.payment_method == self.PaymentMethod.ONLINE
            and self.payment_status == self.PaymentStatus.PENDING
        )

    class Meta:
        ordering = ["-placed_at"]

    def __str__(self):
        return self.order_number

    @staticmethod
    def generate_order_number() -> str:
        return f"ML{uuid.uuid4().hex[:8].upper()}"

    def recalculate_totals(self):
        self.subtotal = sum(
            (item.line_total for item in self.items.all()),
            Decimal("0.00"),
        )
        fee = Decimal("0.00") if self.fulfillment_type in (
            self.FulfillmentType.PICKUP,
            self.FulfillmentType.DINE_IN,
        ) else self.delivery_fee
        self.delivery_fee = fee
        discounted = (self.subtotal - self.discount_amount).quantize(Decimal("0.01"))
        if discounted < 0:
            discounted = Decimal("0.00")
        self.total = (discounted + fee).quantize(Decimal("0.01"))
        self.save(
            update_fields=[
                "subtotal",
                "delivery_fee",
                "discount_amount",
                "total",
                "updated_at",
            ]
        )


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    description = models.CharField(max_length=200, blank=True)
    percent_off = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00")
    )
    amount_off = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    min_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    is_active = models.BooleanField(default=True)
    valid_until = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code

    def discount_for(self, subtotal: Decimal) -> Decimal:
        if subtotal < self.min_order_amount:
            return Decimal("0.00")
        if self.percent_off > 0:
            return (subtotal * self.percent_off / Decimal("100")).quantize(Decimal("0.01"))
        return min(self.amount_off, subtotal).quantize(Decimal("0.01"))


class FlashDeal(models.Model):
    """Timed happy-hour / flash offer shown on home + menu."""

    title = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    percent_off = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10.00"))
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    foods = models.ManyToManyField(Food, blank=True, related_name="flash_deals")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts_at"]

    def __str__(self):
        return self.title

    @property
    def is_live(self) -> bool:
        now = timezone.now()
        return self.is_active and self.starts_at <= now <= self.ends_at


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    food = models.ForeignKey(Food, on_delete=models.PROTECT)
    food_name = models.CharField(max_length=150)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}x {self.food_name}"


class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_history")
    status = models.CharField(max_length=30, choices=Order.Status.choices)
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "order status histories"

    def __str__(self):
        return f"{self.order.order_number} → {self.status}"
