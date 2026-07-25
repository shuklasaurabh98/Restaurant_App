"""Order views — place, pay, confirm, track."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import DetailView, FormView, ListView, TemplateView

from apps.cart.services import CartService, get_or_create_cart_user
from apps.accounts.models import Address
from apps.menu.models import Food

from .forms import CheckoutForm
from .models import Order
from .payments import PaymentError, amount_to_paise, razorpay_configured, verify_payment_signature
from .services import OrderService


def _format_saved_address(address: Address) -> str:
    line2 = f", {address.line2}" if address.line2 else ""
    return (
        f"{address.full_name}, {address.phone}, {address.line1}{line2}, "
        f"{address.city}, {address.state} {address.postal_code}, {address.country}"
    )


def _send_order_confirmation_email(request, order: Order) -> None:
    """
    Send a plain-text email with an order summary and a receipt link.

    Uses the configured Django email backend (console in dev/tests).
    """
    if not getattr(order, "customer_email", ""):
        return

    receipt_path = reverse(
        "orders:receipt", kwargs={"order_number": order.order_number}
    )
    receipt_url = (
        request.build_absolute_uri(receipt_path) if request is not None else receipt_path
    )

    lines = [
        f"- {item.quantity}× {item.food_name}: ₹{item.line_total}"
        for item in order.items.all()
    ]
    items_text = "\n".join(lines) if lines else "—"

    subject = f"Order confirmed — {order.order_number}"
    body = (
        f"Hi {order.customer_name},\n\n"
        f"Thanks for your order. Your order has been confirmed and is being prepared.\n\n"
        f"Order: {order.order_number}\n"
        f"Placed at: {order.placed_at}\n"
        f"Status: {order.get_status_display()}\n"
        f"Payment: {order.get_payment_method_display()} · {order.get_payment_status_display()}\n"
        f"Fulfillment: {order.get_fulfillment_type_display()}\n\n"
        f"Items:\n{items_text}\n\n"
        f"Subtotal: ₹{order.subtotal}\n"
        f"Delivery: ₹{order.delivery_fee}\n"
        f"Discount: -₹{order.discount_amount}\n"
        f"Total: ₹{order.total}\n\n"
        f"Receipt: {receipt_url}\n\n"
        f"You can also view live updates in Notifications.\n"
    )

    send_mail(
        subject=subject,
        message=body,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", ""),
        recipient_list=[order.customer_email],
        fail_silently=True,
    )


class OrderListView(LoginRequiredMixin, ListView):
    model = Order
    template_name = "orders/order_list.html"
    context_object_name = "orders"
    paginate_by = 10

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


class OrderAgainView(LoginRequiredMixin, View):
    """Re-add items from a past order into the cart."""

    def post(self, request, order_number):
        order = get_object_or_404(
            Order.objects.prefetch_related("items__food"),
            order_number=order_number,
            user=request.user,
        )
        added = 0
        for item in order.items.all():
            if item.food_id and item.food.is_available:
                CartService.add_item(request.user, item.food, item.quantity)
                added += 1
        if not added:
            messages.warning(request, "None of those dishes are available right now.")
            return redirect("orders:list")
        messages.success(request, f"Added {added} item(s) from {order.order_number} to your cart.")
        return redirect("cart:detail")


def _redirect_after_place(request, order: Order):
    if order.needs_payment:
        messages.info(request, "Complete payment to confirm your order.")
        return redirect("orders:payment", order_number=order.order_number)
    messages.success(request, "Order placed successfully!")
    return redirect("orders:confirmation", order_number=order.order_number)


class CheckoutCartView(FormView):
    template_name = "orders/checkout.html"
    form_class = CheckoutForm

    def dispatch(self, request, *args, **kwargs):
        cart_user = get_or_create_cart_user(request)
        cart = CartService.get_or_create_cart(cart_user)
        if not cart.items.exists():
            messages.warning(request, "Your cart is empty. Add items from the menu first.")
            return redirect("menu:list")
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        user = self.request.user
        initial = {
            "payment_method": Order.PaymentMethod.COD,
            "fulfillment_type": Order.FulfillmentType.DELIVERY,
        }
        if user.is_authenticated:
            default_address = (
                user.addresses.filter(is_default=True).first() or user.addresses.first()
            )
            if default_address:
                initial["delivery_address"] = _format_saved_address(default_address)
            initial.update(
                {
                    "customer_name": user.get_full_name() or user.display_name,
                    "customer_phone": user.phone or "",
                    "customer_email": user.email or "",
                }
            )
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart_user = get_or_create_cart_user(self.request)
        cart = CartService.get_or_create_cart(cart_user)
        items = cart.items.select_related("food")
        subtotal = cart.subtotal
        delivery = OrderService.DELIVERY_FEE
        saved_addresses = None
        loyalty_points = 0
        if self.request.user.is_authenticated:
            saved_addresses = self.request.user.addresses.all()
            try:
                loyalty_points = self.request.user.loyalty_account.points
            except Exception:
                loyalty_points = 0
        context.update(
            {
                "checkout_mode": "cart",
                "items": items,
                "subtotal": subtotal,
                "delivery_fee": delivery,
                "total": subtotal + delivery,
                "free_delivery_min": OrderService.FREE_DELIVERY_MIN,
                "saved_addresses": saved_addresses,
                "loyalty_points": loyalty_points,
            }
        )
        return context

    def form_valid(self, form):
        try:
            cart_user = get_or_create_cart_user(self.request)
            order = OrderService.place_from_cart(
                user=cart_user,
                customer_name=form.cleaned_data["customer_name"],
                customer_phone=form.cleaned_data["customer_phone"],
                customer_email=form.cleaned_data.get("customer_email", "")
                or (self.request.user.email if self.request.user.is_authenticated else ""),
                delivery_address=form.cleaned_data.get("delivery_address", ""),
                special_instructions=form.cleaned_data.get("special_instructions", ""),
                payment_method=form.cleaned_data["payment_method"],
                fulfillment_type=form.cleaned_data["fulfillment_type"],
                coupon_code=form.cleaned_data.get("coupon_code", ""),
                loyalty_redeem=form.cleaned_data.get("redeem_points", False),
            )
            tip = form.cleaned_data.get("tip_amount") or 0
            if tip:
                order.tip_amount = tip
                order.total = (order.total + tip).quantize(__import__("decimal").Decimal("0.01"))
                order.save(update_fields=["tip_amount", "total", "updated_at"])
            table_id = self.request.session.get("dine_in_table_id")
            table_no = self.request.session.get("dine_in_table_number")
            if table_id or table_no:
                order.fulfillment_type = Order.FulfillmentType.DINE_IN
                order.table_number = table_no or ""
                if table_id:
                    order.dining_table_id = table_id
                order.delivery_address = f"Dine-in · Table {order.table_number or table_id}"
                order.delivery_fee = __import__("decimal").Decimal("0.00")
                order.save(
                    update_fields=[
                        "fulfillment_type",
                        "table_number",
                        "dining_table_id",
                        "delivery_address",
                        "delivery_fee",
                        "updated_at",
                    ]
                )
                order.recalculate_totals()
                if tip:
                    order.tip_amount = tip
                    order.total = (order.total + tip).quantize(__import__("decimal").Decimal("0.01"))
                    order.save(update_fields=["tip_amount", "total", "updated_at"])
                self.request.session.pop("dine_in_table_id", None)
                self.request.session.pop("dine_in_table_number", None)
            group = self.request.session.get("group_order_code")
            if group:
                order.group_order_code = group
                order.save(update_fields=["group_order_code", "updated_at"])
        except (ValueError, PaymentError) as exc:
            messages.error(self.request, str(exc))
            return redirect("cart:detail")

        # Allow guests to access confirmation/track pages after checkout.
        if not self.request.user.is_authenticated:
            guest_orders = self.request.session.get("guest_orders", [])
            if order.order_number not in guest_orders:
                guest_orders.append(order.order_number)
                self.request.session["guest_orders"] = guest_orders

        if not order.needs_payment:
            _send_order_confirmation_email(self.request, order)
        return _redirect_after_place(self.request, order)


class CheckoutItemView(FormView):
    """Quick order for a single menu item (guest checkout allowed)."""

    template_name = "orders/checkout.html"
    form_class = CheckoutForm

    def dispatch(self, request, *args, **kwargs):
        self.food = get_object_or_404(Food, slug=kwargs["slug"], is_available=True)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        user = self.request.user
        initial = {
            "payment_method": Order.PaymentMethod.COD,
            "fulfillment_type": Order.FulfillmentType.DELIVERY,
            "quantity": int(self.request.GET.get("qty", 1) or 1),
        }
        if user.is_authenticated:
            default_address = (
                user.addresses.filter(is_default=True).first() or user.addresses.first()
            )
            if default_address:
                initial["delivery_address"] = _format_saved_address(default_address)
            initial.update(
                {
                    "customer_name": user.get_full_name() or user.display_name,
                    "customer_phone": user.phone or "",
                    "customer_email": user.email or "",
                }
            )
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qty = int(self.request.GET.get("qty", 1) or 1)
        if self.request.method == "POST":
            try:
                qty = int(self.request.POST.get("quantity", qty) or qty)
            except (TypeError, ValueError):
                qty = 1
        qty = max(1, qty)
        unit = self.food.discounted_price
        subtotal = unit * qty
        delivery = OrderService.DELIVERY_FEE
        context.update(
            {
                "checkout_mode": "item",
                "food": self.food,
                "quantity": qty,
                "subtotal": subtotal,
                "delivery_fee": delivery,
                "total": subtotal + delivery,
                "free_delivery_min": OrderService.FREE_DELIVERY_MIN,
            }
        )
        loyalty_points = 0
        if self.request.user.is_authenticated:
            context["saved_addresses"] = self.request.user.addresses.all()
            try:
                loyalty_points = self.request.user.loyalty_account.points
            except Exception:
                loyalty_points = 0
        context["loyalty_points"] = loyalty_points
        return context

    def form_valid(self, form):
        qty = form.cleaned_data.get("quantity") or 1
        try:
            order = OrderService.place_single_item(
                user=self.request.user,
                food=self.food,
                quantity=qty,
                customer_name=form.cleaned_data["customer_name"],
                customer_phone=form.cleaned_data["customer_phone"],
                customer_email=form.cleaned_data.get("customer_email", "")
                or (self.request.user.email if self.request.user.is_authenticated else ""),
                delivery_address=form.cleaned_data.get("delivery_address", ""),
                special_instructions=form.cleaned_data.get("special_instructions", ""),
                payment_method=form.cleaned_data["payment_method"],
                fulfillment_type=form.cleaned_data["fulfillment_type"],
                coupon_code=form.cleaned_data.get("coupon_code", ""),
                loyalty_redeem=form.cleaned_data.get("redeem_points", False),
            )
        except (ValueError, PaymentError) as exc:
            messages.error(self.request, str(exc))
            return redirect("menu:detail", slug=self.food.slug)
        guest_orders = self.request.session.get("guest_orders", [])
        if order.order_number not in guest_orders:
            guest_orders.append(order.order_number)
            self.request.session["guest_orders"] = guest_orders

        if not order.needs_payment:
            _send_order_confirmation_email(self.request, order)
        return _redirect_after_place(self.request, order)


class OrderPaymentView(DetailView):
    """Razorpay Checkout page for unpaid online orders."""

    model = Order
    template_name = "orders/payment.html"
    context_object_name = "order"
    slug_field = "order_number"
    slug_url_kwarg = "order_number"

    def get_queryset(self):
        return Order.objects.prefetch_related("items")

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not _user_can_access_order(request, self.object):
            messages.error(request, "Order not found.")
            return redirect("home:index")
        if self.object.payment_status == Order.PaymentStatus.PAID:
            return redirect("orders:confirmation", order_number=self.object.order_number)
        if self.object.payment_method != Order.PaymentMethod.ONLINE:
            return redirect("orders:confirmation", order_number=self.object.order_number)
        try:
            OrderService.ensure_razorpay_order(self.object)
            self.object.refresh_from_db()
        except PaymentError as exc:
            messages.error(request, str(exc))
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = self.object
        configured = razorpay_configured()
        demo = not configured or (order.razorpay_order_id or "").startswith("order_demo_")
        context.update(
            {
                "razorpay_key_id": getattr(settings, "RAZORPAY_KEY_ID", "") or "",
                "razorpay_amount_paise": amount_to_paise(order.total),
                "razorpay_configured": configured and not demo,
                "payment_demo_mode": demo,
                "allow_dev_bypass": bool(getattr(settings, "DEBUG", False)),
                "verify_url": reverse(
                    "orders:payment_verify",
                    kwargs={"order_number": order.order_number},
                ),
                "site_name": getattr(settings, "SITE_NAME", "Restaurant"),
            }
        )
        return context


class OrderPaymentVerifyView(View):
    """Verify Razorpay payment (or demo payment) and confirm the order."""

    def post(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number)
        if not _user_can_access_order(request, order):
            return JsonResponse({"ok": False, "error": "Order not found."}, status=404)

        if order.payment_status == Order.PaymentStatus.PAID:
            return JsonResponse(
                {
                    "ok": True,
                    "redirect": reverse(
                        "orders:confirmation",
                        kwargs={"order_number": order.order_number},
                    ),
                }
            )

        if order.payment_method != Order.PaymentMethod.ONLINE:
            return HttpResponseBadRequest("Not an online payment order.")

        rzp_order_id = request.POST.get("razorpay_order_id", "").strip()
        rzp_payment_id = request.POST.get("razorpay_payment_id", "").strip()
        rzp_signature = request.POST.get("razorpay_signature", "").strip()
        demo = request.POST.get("demo") == "1"

        # Dev bypass: allow completing payment without Razorpay checkout while DEBUG=True
        if demo and settings.DEBUG:
            rzp_order_id = order.razorpay_order_id or f"order_demo_{order.order_number}"
            rzp_payment_id = f"pay_demo_{order.order_number}"
            rzp_signature = "demo_signature"
            # Accept demo signature against whatever order id we stored
            OrderService.mark_payment_paid(
                order,
                razorpay_payment_id=rzp_payment_id,
                razorpay_signature=rzp_signature,
            )
            _send_order_confirmation_email(request, order)
            messages.success(request, "Test payment completed (dev bypass).")
            return JsonResponse(
                {
                    "ok": True,
                    "redirect": reverse(
                        "orders:confirmation",
                        kwargs={"order_number": order.order_number},
                    ),
                }
            )

        if demo and not razorpay_configured():
            rzp_order_id = order.razorpay_order_id or f"order_demo_{order.order_number}"
            rzp_payment_id = f"pay_demo_{order.order_number}"
            rzp_signature = "demo_signature"

        if not rzp_order_id or not rzp_payment_id or not rzp_signature:
            OrderService.mark_payment_failed(order)
            return JsonResponse({"ok": False, "error": "Missing payment details."}, status=400)

        if rzp_order_id != order.razorpay_order_id:
            OrderService.mark_payment_failed(order)
            return JsonResponse({"ok": False, "error": "Order mismatch."}, status=400)

        if not verify_payment_signature(
            razorpay_order_id=rzp_order_id,
            razorpay_payment_id=rzp_payment_id,
            razorpay_signature=rzp_signature,
        ):
            OrderService.mark_payment_failed(order)
            return JsonResponse(
                {"ok": False, "error": "Payment verification failed."},
                status=400,
            )

        OrderService.mark_payment_paid(
            order,
            razorpay_payment_id=rzp_payment_id,
            razorpay_signature=rzp_signature,
        )
        _send_order_confirmation_email(request, order)
        messages.success(request, "Payment successful! We got your order.")
        return JsonResponse(
            {
                "ok": True,
                "redirect": reverse(
                    "orders:confirmation",
                    kwargs={"order_number": order.order_number},
                ),
            }
        )


def _user_can_access_order(request, order: Order) -> bool:
    if request.user.is_authenticated and order.user_id == request.user.id:
        return True
    if order.order_number in request.session.get("guest_orders", []):
        return True
    return False


class OrderConfirmationView(DetailView):
    model = Order
    template_name = "orders/confirmation.html"
    context_object_name = "order"
    slug_field = "order_number"
    slug_url_kwarg = "order_number"

    def get_queryset(self):
        return Order.objects.prefetch_related("items", "status_history")

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not _user_can_access_order(request, self.object):
            messages.error(request, "Order not found.")
            return redirect("home:index")
        if self.object.needs_payment:
            return redirect("orders:payment", order_number=self.object.order_number)
        return super().get(request, *args, **kwargs)


class OrderTrackView(DetailView):
    model = Order
    template_name = "orders/track.html"
    context_object_name = "order"
    slug_field = "order_number"
    slug_url_kwarg = "order_number"

    def get_queryset(self):
        return Order.objects.prefetch_related("items", "status_history")

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not _user_can_access_order(request, self.object):
            messages.error(request, "Order not found.")
            return redirect("home:index")
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        steps = [
            Order.Status.AWAITING_PAYMENT,
            Order.Status.PLACED,
            Order.Status.CONFIRMED,
            Order.Status.PREPARING,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ]
        if self.object.payment_method == Order.PaymentMethod.COD:
            steps = steps[1:]
        if self.object.fulfillment_type == Order.FulfillmentType.PICKUP:
            steps = [s for s in steps if s != Order.Status.OUT_FOR_DELIVERY]

        current = self.object.status
        if current == Order.Status.CANCELLED:
            context["timeline"] = []
            context["cancelled"] = True
            return context
        try:
            current_idx = steps.index(current)
        except ValueError:
            current_idx = 0
        timeline = []
        for i, step in enumerate(steps):
            timeline.append(
                {
                    "status": step,
                    "label": dict(Order.Status.choices).get(step, step),
                    "done": i <= current_idx,
                    "active": i == current_idx,
                }
            )
        context["timeline"] = timeline
        context["cancelled"] = False
        if timeline:
            done = sum(1 for s in timeline if s["done"])
            context["progress_pct"] = int((done / len(timeline)) * 100)
        else:
            context["progress_pct"] = 0
        return context


class OrderTrackStatusAPIView(View):
    """JSON poll endpoint for live tracking UI."""

    def get(self, request, order_number):
        order = get_object_or_404(
            Order.objects.prefetch_related("status_history"),
            order_number=order_number,
        )
        if not _user_can_access_order(request, order):
            return JsonResponse({"detail": "Not found"}, status=404)

        steps = [
            Order.Status.AWAITING_PAYMENT,
            Order.Status.PLACED,
            Order.Status.CONFIRMED,
            Order.Status.PREPARING,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ]
        if order.payment_method == Order.PaymentMethod.COD:
            steps = steps[1:]
        if order.fulfillment_type == Order.FulfillmentType.PICKUP:
            steps = [s for s in steps if s != Order.Status.OUT_FOR_DELIVERY]
        if getattr(order, "fulfillment_type", None) == "dine_in":
            steps = [s for s in steps if s != Order.Status.OUT_FOR_DELIVERY]

        terminal = order.status in (Order.Status.DELIVERED, Order.Status.CANCELLED)
        done = []
        active = order.status
        if order.status != Order.Status.CANCELLED:
            try:
                idx = steps.index(order.status)
            except ValueError:
                idx = 0
            done = steps[: idx + 1]
        eta = ""
        if order.estimated_ready_at:
            eta = order.estimated_ready_at.strftime("%-I:%M %p")
        return JsonResponse(
            {
                "status": order.status,
                "status_display": order.get_status_display(),
                "active": active,
                "done": done,
                "eta": eta,
                "terminal": terminal,
                "payment_status": order.payment_status,
            }
        )


class OrderReceiptView(DetailView):
    model = Order
    template_name = "orders/receipt.html"
    context_object_name = "order"
    slug_field = "order_number"
    slug_url_kwarg = "order_number"

    def get_queryset(self):
        return Order.objects.prefetch_related("items")

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not _user_can_access_order(request, self.object):
            messages.error(request, "Order not found.")
            return redirect("home:index")
        return super().get(request, *args, **kwargs)

class OnlineOrderLandingView(TemplateView):
    """Order Online landing — specials, offers, and quick paths into the menu."""

    template_name = "orders/online.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        offers = (
            Food.objects.filter(is_available=True, discount__gt=0)
            .select_related("category")
            .order_by("-discount", "-is_popular", "name")
        )
        popular = (
            Food.objects.filter(is_available=True, is_popular=True)
            .select_related("category")
            .order_by("-rating", "name")[:8]
        )
        featured = (
            Food.objects.filter(is_available=True, is_featured=True)
            .select_related("category")
            .order_by("-discount", "name")[:6]
        )
        context.update(
            {
                "hero_offers": list(offers[:3]),
                "special_offers": list(offers[:12]),
                "popular_foods": list(popular),
                "featured_foods": list(featured),
                "offer_count": offers.count(),
                "promos": [
                    {
                        "title": "Free delivery",
                        "blurb": "On orders above ₹499",
                        "icon": "bi-bicycle",
                    },
                    {
                        "title": "Combo deals",
                        "blurb": "Save up to 15% on family meals",
                        "icon": "bi-basket2",
                    },
                    {
                        "title": "Today’s specials",
                        "blurb": f"{offers.count()} dishes on discount now",
                        "icon": "bi-percent",
                    },
                ],
            }
        )
        return context


class RazorpayWebhookView(View):
    """Razorpay payment webhook (signature verified when secret configured)."""

    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def post(self, request):
        import json

        from .payments import verify_webhook_signature

        body = request.body
        signature = request.META.get("HTTP_X_RAZORPAY_SIGNATURE", "")
        if not verify_webhook_signature(body, signature):
            # Allow unsigned in DEBUG when secret empty (local)
            from django.conf import settings as djsettings
            from .payments import razorpay_configured

            if not (djsettings.DEBUG and not getattr(djsettings, "RAZORPAY_WEBHOOK_SECRET", "")):
                return JsonResponse({"ok": False}, status=400)
        try:
            payload = json.loads(body.decode() or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"ok": False}, status=400)
        event = payload.get("event", "")
        entity = (payload.get("payload") or {}).get("payment", {}).get("entity") or {}
        payment_id = entity.get("id", "")
        order_id = entity.get("order_id", "")
        if event == "payment.captured" and order_id:
            order = Order.objects.filter(razorpay_order_id=order_id).first()
            if order and order.payment_status != Order.PaymentStatus.PAID:
                order.payment_status = Order.PaymentStatus.PAID
                order.razorpay_payment_id = payment_id or order.razorpay_payment_id
                if order.status == Order.Status.AWAITING_PAYMENT:
                    order.status = Order.Status.PLACED
                order.save(
                    update_fields=[
                        "payment_status",
                        "razorpay_payment_id",
                        "status",
                        "updated_at",
                    ]
                )
                OrderService._record_status(order, order.status)
        return JsonResponse({"ok": True})


class OrderRefundView(LoginRequiredMixin, View):
    """Staff/manager refund for a paid online order."""

    def post(self, request, order_number):
        from decimal import Decimal

        from django.utils import timezone

        if not (request.user.is_staff or getattr(request.user, "role", "") == "manager"):
            messages.error(request, "Not allowed.")
            return redirect("home:index")
        order = get_object_or_404(Order, order_number=order_number)
        if order.payment_status != Order.PaymentStatus.PAID:
            messages.error(request, "Only paid orders can be refunded.")
            return redirect("staff:kitchen")
        amount = order.total
        order.refund_amount = amount
        order.refunded_at = timezone.now()
        order.payment_status = Order.PaymentStatus.FAILED
        order.status = Order.Status.CANCELLED
        order.save(
            update_fields=[
                "refund_amount",
                "refunded_at",
                "payment_status",
                "status",
                "updated_at",
            ]
        )
        OrderService._record_status(order, Order.Status.CANCELLED)
        messages.success(request, f"Refund recorded for {order.order_number} (₹{amount}).")
        return redirect("dashboard:owner")
