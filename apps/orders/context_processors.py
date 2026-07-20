"""Template context for cart count and unread notifications."""

from apps.cart.services import CartService
from apps.notifications.services import NotificationService


def order_chrome(request):
    cart_count = 0
    unread_notifications = 0
    if request.user.is_authenticated:
        cart = CartService.get_or_create_cart(request.user)
        cart_count = cart.item_count
        unread_notifications = NotificationService.unread_count(request.user)
    return {
        "cart_count": cart_count,
        "unread_notifications": unread_notifications,
    }
