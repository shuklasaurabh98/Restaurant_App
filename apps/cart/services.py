"""Cart service layer."""

import secrets

from django.contrib.auth import get_user_model
from django.db import transaction

from apps.menu.models import Food

from .models import Cart, CartItem

User = get_user_model()


class CartService:
    @staticmethod
    def get_or_create_cart(user) -> Cart:
        cart, _ = Cart.objects.get_or_create(user=user)
        return cart

    @classmethod
    @transaction.atomic
    def add_item(cls, user, food: Food, quantity: int = 1) -> CartItem:
        quantity = max(1, int(quantity))
        cart = cls.get_or_create_cart(user)
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            food=food,
            defaults={"quantity": quantity},
        )
        if not created:
            item.quantity += quantity
            item.save(update_fields=["quantity", "updated_at"])
        return item

    @classmethod
    @transaction.atomic
    def update_quantity(cls, user, item_id: int, quantity: int) -> CartItem | None:
        cart = cls.get_or_create_cart(user)
        try:
            item = cart.items.select_related("food").get(pk=item_id)
        except CartItem.DoesNotExist:
            return None
        quantity = int(quantity)
        if quantity <= 0:
            item.delete()
            return None
        item.quantity = quantity
        item.save(update_fields=["quantity", "updated_at"])
        return item

    @classmethod
    def remove_item(cls, user, item_id: int) -> bool:
        cart = cls.get_or_create_cart(user)
        deleted, _ = cart.items.filter(pk=item_id).delete()
        return deleted > 0

    @classmethod
    def clear(cls, user) -> None:
        cart = cls.get_or_create_cart(user)
        cart.items.all().delete()


def get_or_create_cart_user(request):
    """
    Return a user to attach cart records to.

    - Authenticated users: use request.user
    - Guests: create a temporary "guest cart user" tied to the browser session
    """
    if request.user.is_authenticated:
        return request.user

    if not request.session.session_key:
        request.session.save()

    guest_id = request.session.get("guest_cart_user_id")
    if guest_id:
        try:
            return User.objects.get(pk=guest_id)
        except User.DoesNotExist:
            pass

    email = f"guest_{request.session.session_key}@guest.local"
    guest_user, created = User.objects.get_or_create(
        email=email,
        defaults={
            "first_name": "Guest",
            "last_name": "Customer",
            "is_active": True,
        },
    )
    if created or not guest_user.has_usable_password():
        guest_user.set_password(secrets.token_urlsafe(24))
        guest_user.save(update_fields=["password"])

    request.session["guest_cart_user_id"] = guest_user.id
    return guest_user
