"""Cart views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from apps.menu.models import Food

from .services import CartService, get_or_create_cart_user


class CartDetailView(TemplateView):
    template_name = "cart/cart_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart_user = get_or_create_cart_user(self.request)
        cart = CartService.get_or_create_cart(cart_user)
        items = cart.items.select_related("food", "food__category")
        context["cart"] = cart
        context["items"] = items
        context["subtotal"] = cart.subtotal
        import secrets

        if not self.request.session.get("group_order_code"):
            self.request.session["group_order_code"] = secrets.token_hex(4).upper()
        if self.request.GET.get("group"):
            self.request.session["group_order_code"] = self.request.GET.get("group")[:20]
        context["group_code"] = self.request.session.get("group_order_code")
        return context


class AddToCartView(View):
    def post(self, request, slug):
        food = get_object_or_404(Food, slug=slug, is_available=True)
        qty = int(request.POST.get("quantity", 1) or 1)
        cart_user = get_or_create_cart_user(request)
        CartService.add_item(cart_user, food, qty)
        messages.success(request, f"{food.name} added to your cart.")
        next_url = request.POST.get("next") or reverse("cart:detail")
        return redirect(next_url)


class UpdateCartItemView(View):
    def post(self, request, item_id):
        qty = int(request.POST.get("quantity", 1) or 1)
        cart_user = get_or_create_cart_user(request)
        CartService.update_quantity(cart_user, item_id, qty)
        messages.info(request, "Cart updated.")
        return redirect("cart:detail")


class RemoveCartItemView(View):
    def post(self, request, item_id):
        cart_user = get_or_create_cart_user(request)
        CartService.remove_item(cart_user, item_id)
        messages.info(request, "Item removed from cart.")
        return redirect("cart:detail")


@login_required
def cart_count_partial(request):
    cart = CartService.get_or_create_cart(request.user)
    from django.http import JsonResponse

    return JsonResponse({"count": cart.item_count})
