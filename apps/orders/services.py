"""Order placement and status services."""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.cart.services import CartService
from apps.accounts.models import LoyaltyAccount
from apps.menu.models import Food
from apps.notifications.services import NotificationService

from .models import Coupon, Order, OrderItem, OrderStatusHistory
from .payments import PaymentError, create_razorpay_order

STATUS_MESSAGES = {
    Order.Status.AWAITING_PAYMENT: "Order created. Complete payment to confirm.",
    Order.Status.PLACED: "We got your order! Our kitchen has received it.",
    Order.Status.CONFIRMED: "Order confirmed. We're getting things ready.",
    Order.Status.PREPARING: "Your food is being prepared by our chefs.",
    Order.Status.OUT_FOR_DELIVERY: "Your order is out for delivery.",
    Order.Status.DELIVERED: "Order delivered. Enjoy your meal!",
    Order.Status.CANCELLED: "Your order was cancelled.",
}


class OrderService:
    DELIVERY_FEE = Decimal("40.00")
    FREE_DELIVERY_MIN = Decimal("499.00")
    PREP_MINUTES = 35
    DELIVERY_MINUTES = 25

    @classmethod
    def resolve_coupon(cls, code: str, subtotal: Decimal) -> tuple[str, Decimal]:
        code = (code or "").strip().upper()
        if not code:
            return "", Decimal("0.00")
        coupon = Coupon.objects.filter(code__iexact=code, is_active=True).first()
        if not coupon:
            raise ValueError("Invalid coupon code.")
        if coupon.valid_until and coupon.valid_until < timezone.localdate():
            raise ValueError("This coupon has expired.")
        amount = coupon.discount_for(subtotal)
        if amount <= 0:
            raise ValueError(
                f"Coupon requires a minimum order of ₹{coupon.min_order_amount}."
            )
        return coupon.code, amount

    @classmethod
    @transaction.atomic
    def place_from_cart(
        cls,
        *,
        user,
        customer_name: str,
        customer_phone: str,
        delivery_address: str = "",
        special_instructions: str = "",
        payment_method: str = Order.PaymentMethod.COD,
        fulfillment_type: str = Order.FulfillmentType.DELIVERY,
        coupon_code: str = "",
        customer_email: str = "",
        loyalty_redeem: bool = False,
    ) -> Order:
        if not user or not user.is_authenticated:
            raise ValueError("Please log in to checkout from cart.")
        cart = CartService.get_or_create_cart(user)
        items = list(cart.items.select_related("food"))
        if not items:
            raise ValueError("Your cart is empty.")
        order = cls._create_order(
            user=user,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email or getattr(user, "email", ""),
            delivery_address=delivery_address,
            special_instructions=special_instructions,
            payment_method=payment_method,
            fulfillment_type=fulfillment_type,
            coupon_code=coupon_code,
            loyalty_redeem=loyalty_redeem,
            lines=[(item.food, item.quantity) for item in items],
        )
        CartService.clear(user)
        return order

    @classmethod
    @transaction.atomic
    def place_single_item(
        cls,
        *,
        user,
        food: Food,
        quantity: int,
        customer_name: str,
        customer_phone: str,
        delivery_address: str = "",
        special_instructions: str = "",
        payment_method: str = Order.PaymentMethod.COD,
        fulfillment_type: str = Order.FulfillmentType.DELIVERY,
        coupon_code: str = "",
        customer_email: str = "",
        loyalty_redeem: bool = False,
    ) -> Order:
        quantity = max(1, int(quantity))
        if not food.is_available:
            raise ValueError("This item is currently unavailable.")
        return cls._create_order(
            user=user if user and user.is_authenticated else None,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email,
            delivery_address=delivery_address,
            special_instructions=special_instructions,
            payment_method=payment_method,
            fulfillment_type=fulfillment_type,
            coupon_code=coupon_code,
            loyalty_redeem=loyalty_redeem,
            lines=[(food, quantity)],
        )

    @classmethod
    def _create_order(
        cls,
        *,
        user,
        customer_name,
        customer_phone,
        customer_email,
        delivery_address,
        special_instructions,
        payment_method,
        fulfillment_type,
        coupon_code,
        loyalty_redeem: bool,
        lines: list[tuple[Food, int]],
    ) -> Order:
        is_online = payment_method == Order.PaymentMethod.ONLINE
        is_pickup = fulfillment_type in (
            Order.FulfillmentType.PICKUP,
            Order.FulfillmentType.DINE_IN,
        )
        if not is_pickup and not (delivery_address or "").strip():
            raise ValueError("Delivery address is required for delivery orders.")

        initial_status = (
            Order.Status.AWAITING_PAYMENT if is_online else Order.Status.PLACED
        )
        payment_status = (
            Order.PaymentStatus.PENDING
            if is_online
            else Order.PaymentStatus.NOT_REQUIRED
        )

        eta_minutes = cls.PREP_MINUTES + (0 if is_pickup else cls.DELIVERY_MINUTES)
        fee = Decimal("0.00") if is_pickup else cls.DELIVERY_FEE

        if fulfillment_type == Order.FulfillmentType.DINE_IN:
            address_text = "Dine-in table"
        elif is_pickup:
            address_text = "Pickup at restaurant"
        else:
            address_text = delivery_address

        order = Order.objects.create(
            order_number=Order.generate_order_number(),
            user=user,
            status=initial_status,
            payment_method=payment_method,
            payment_status=payment_status,
            fulfillment_type=fulfillment_type,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email or "",
            delivery_address=address_text,
            special_instructions=special_instructions,
            delivery_fee=fee,
            estimated_ready_at=timezone.now() + timedelta(minutes=eta_minutes),
        )
        for food, qty in lines:
            unit = food.discounted_price
            OrderItem.objects.create(
                order=order,
                food=food,
                food_name=food.name,
                unit_price=unit,
                quantity=qty,
                line_total=(unit * qty).quantize(Decimal("0.01")),
            )
        order.recalculate_totals()

        # Free delivery threshold
        if (
            not is_pickup
            and order.subtotal >= cls.FREE_DELIVERY_MIN
            and order.delivery_fee > 0
        ):
            order.delivery_fee = Decimal("0.00")
            order.save(update_fields=["delivery_fee", "updated_at"])

        if coupon_code:
            code, amount = cls.resolve_coupon(coupon_code, order.subtotal)
            order.coupon_code = code
            order.discount_amount = amount
            order.save(update_fields=["coupon_code", "discount_amount", "updated_at"])

        if loyalty_redeem and user:
            loyalty_account, _ = LoyaltyAccount.objects.get_or_create(user=user, defaults={"points": 0})
            if loyalty_account.points > 0:
                remaining = (order.subtotal - order.discount_amount).quantize(Decimal("0.01"))
                max_points = max(0, int(remaining))
                points_to_redeem = min(loyalty_account.points, max_points)
                if points_to_redeem > 0:
                    loyalty_discount = Decimal(points_to_redeem).quantize(Decimal("0.01"))
                    loyalty_account.points -= points_to_redeem
                    loyalty_account.save(update_fields=["points"])
                    order.discount_amount = (order.discount_amount + loyalty_discount).quantize(Decimal("0.01"))
                    order.save(update_fields=["discount_amount", "updated_at"])

        order.recalculate_totals()
        cls._record_status(order, initial_status)

        if is_online:
            cls._attach_razorpay_order(order)
            if user:
                track_url = reverse(
                    "orders:payment", kwargs={"order_number": order.order_number}
                )
                NotificationService.notify(
                    user=user,
                    title="Complete your payment",
                    message=(
                        f"Order {order.order_number} is waiting for payment of ₹{order.total}."
                    ),
                    link=track_url,
                    notification_type="order",
                )
            return order

        if user:
            track_url = reverse("orders:track", kwargs={"order_number": order.order_number})
            NotificationService.notify(
                user=user,
                title="Order placed successfully",
                message=(
                    f"We got your order {order.order_number}. "
                    f"Estimated ready around {order.estimated_ready_at.strftime('%I:%M %p')}."
                ),
                link=track_url,
                notification_type="order",
            )
        cls.update_status(order, Order.Status.CONFIRMED, notify=bool(user))
        cls.update_status(order, Order.Status.PREPARING, notify=bool(user))
        return order

    @classmethod
    def _attach_razorpay_order(cls, order: Order) -> Order:
        try:
            rzp = create_razorpay_order(receipt=order.order_number, amount=order.total)
        except PaymentError:
            raise
        order.razorpay_order_id = rzp["id"]
        order.save(update_fields=["razorpay_order_id", "updated_at"])
        return order

    @classmethod
    @transaction.atomic
    def mark_payment_paid(
        cls,
        order: Order,
        *,
        razorpay_payment_id: str = "",
        razorpay_signature: str = "",
    ) -> Order:
        if order.payment_status == Order.PaymentStatus.PAID:
            return order
        if order.payment_method != Order.PaymentMethod.ONLINE:
            raise ValueError("This order does not require online payment.")

        order.payment_status = Order.PaymentStatus.PAID
        order.razorpay_payment_id = razorpay_payment_id
        order.razorpay_signature = razorpay_signature
        order.save(
            update_fields=[
                "payment_status",
                "razorpay_payment_id",
                "razorpay_signature",
                "updated_at",
            ]
        )

        notify = bool(order.user_id)
        if order.status == Order.Status.AWAITING_PAYMENT:
            cls.update_status(order, Order.Status.PLACED, notify=notify)
            cls.update_status(order, Order.Status.CONFIRMED, notify=notify)
            cls.update_status(order, Order.Status.PREPARING, notify=notify)
        return order

    @classmethod
    @transaction.atomic
    def mark_payment_failed(cls, order: Order) -> Order:
        if order.payment_status == Order.PaymentStatus.PAID:
            return order
        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])
        return order

    @classmethod
    @transaction.atomic
    def ensure_razorpay_order(cls, order: Order) -> Order:
        if order.payment_method != Order.PaymentMethod.ONLINE:
            return order
        if order.payment_status == Order.PaymentStatus.PAID:
            return order
        if order.razorpay_order_id and not order.razorpay_order_id.startswith(
            "order_demo_"
        ):
            if order.payment_status != Order.PaymentStatus.FAILED:
                return order
        order.payment_status = Order.PaymentStatus.PENDING
        if order.status == Order.Status.CANCELLED:
            return order
        if order.status != Order.Status.AWAITING_PAYMENT:
            order.status = Order.Status.AWAITING_PAYMENT
            order.save(update_fields=["status", "payment_status", "updated_at"])
        else:
            order.save(update_fields=["payment_status", "updated_at"])
        return cls._attach_razorpay_order(order)

    @classmethod
    @transaction.atomic
    def update_status(cls, order: Order, status: str, notify: bool = True) -> Order:
        if order.status == status:
            return order
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        cls._record_status(order, status)

        if status == Order.Status.DELIVERED and order.user_id:
            points_earned = int((order.total // Decimal("10")))
            if points_earned > 0:
                loyalty_account, _ = LoyaltyAccount.objects.get_or_create(user=order.user, defaults={"points": 0})
                loyalty_account.points += points_earned
                loyalty_account.save(update_fields=["points", "updated_at"])

        if notify and order.user_id:
            track_url = reverse("orders:track", kwargs={"order_number": order.order_number})
            NotificationService.notify(
                user=order.user,
                title=order.get_status_display(),
                message=STATUS_MESSAGES.get(status, f"Order {order.order_number} updated."),
                link=track_url,
                notification_type="order",
            )
            try:
                from apps.orders.tasks import notify_order_status

                notify_order_status.delay(order.id, status)
            except Exception:
                pass
        return order

    @staticmethod
    def _record_status(order: Order, status: str) -> OrderStatusHistory:
        return OrderStatusHistory.objects.create(
            order=order,
            status=status,
            message=STATUS_MESSAGES.get(status, order.get_status_display()),
        )
