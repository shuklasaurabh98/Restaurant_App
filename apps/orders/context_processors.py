"""Template context for cart count, cart total, and unread notifications."""

from decimal import Decimal

from django.contrib.auth import get_user_model

from apps.cart.services import CartService
from apps.notifications.services import NotificationService

User = get_user_model()


def order_chrome(request):
    cart_count = 0
    cart_subtotal = Decimal("0.00")
    unread_notifications = 0
    if getattr(request, "user", None) and request.user.is_authenticated:
        cart = CartService.get_or_create_cart(request.user)
        cart_count = cart.item_count
        cart_subtotal = cart.subtotal
        unread_notifications = NotificationService.unread_count(request.user)
    else:
        guest_id = request.session.get("guest_cart_user_id") if hasattr(request, "session") else None
        if guest_id:
            try:
                guest = User.objects.get(pk=guest_id)
                cart = CartService.get_or_create_cart(guest)
                cart_count = cart.item_count
                cart_subtotal = cart.subtotal
            except User.DoesNotExist:
                pass
    return {
        "cart_count": cart_count,
        "cart_subtotal": cart_subtotal,
        "unread_notifications": unread_notifications,
    }
