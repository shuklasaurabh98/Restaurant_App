"""Owner analytics dashboard views."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from apps.bookings.models import Booking, DiningTable
from apps.menu.models import Food, Review
from apps.orders.models import Order, OrderItem


class ManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.is_staff:
            return True
        return getattr(user, "role", "") in ("manager", "kitchen", "waiter")


def _labeled_payment_rows(queryset):
    """Annotate payment_method aggregates with human-readable labels."""
    labels = dict(Order.PaymentMethod.choices)
    rows = list(
        queryset.values("payment_method")
        .annotate(count=Count("id"), revenue=Sum("total"))
        .order_by("-count")
    )
    for row in rows:
        row["label"] = labels.get(row["payment_method"], row["payment_method"] or "—")
        row["revenue"] = row["revenue"] or Decimal("0")
    return rows


def _labeled_fulfillment_rows(queryset):
    labels = dict(Order.FulfillmentType.choices)
    rows = list(
        queryset.values("fulfillment_type")
        .annotate(count=Count("id"), revenue=Sum("total"))
        .order_by("-count")
    )
    for row in rows:
        row["label"] = labels.get(row["fulfillment_type"], row["fulfillment_type"] or "—")
        row["revenue"] = row["revenue"] or Decimal("0")
    return rows


def _labeled_booking_status_rows(queryset):
    labels = dict(Booking.Status.choices)
    rows = list(
        queryset.values("status").annotate(count=Count("id")).order_by("-count")
    )
    for row in rows:
        row["label"] = labels.get(row["status"], row["status"] or "—")
    return rows


def _with_share(rows, key="count"):
    total = sum((row.get(key) or 0) for row in rows) or 0
    for row in rows:
        row["share"] = int(round(100 * (row.get(key) or 0) / total)) if total else 0
    return rows


def _with_bar_pct(rows, key="revenue"):
    values = [float(row.get(key) or 0) for row in rows]
    peak = max(values) if values else 0
    for row, value in zip(rows, values):
        row["bar_pct"] = int(round(100 * value / peak)) if peak else 0
    return rows


def _pct_change(current, previous):
    """Return integer % change, or None when previous period had no baseline."""
    current = float(current or 0)
    previous = float(previous or 0)
    if previous == 0:
        return None if current == 0 else 100
    return int(round(100 * (current - previous) / previous))


def _fill_daily_series(rows, start, end):
    """Ensure every calendar day in [start, end] appears in the chart series."""
    by_day = {row["day"]: row for row in rows if row.get("day")}
    filled = []
    cursor = start
    while cursor <= end:
        row = by_day.get(cursor)
        if row is None:
            filled.append(
                {"day": cursor, "count": 0, "revenue": Decimal("0")}
            )
        else:
            row["revenue"] = row.get("revenue") or Decimal("0")
            filled.append(row)
        cursor += timedelta(days=1)
    return filled


class OwnerDashboardView(ManagerRequiredMixin, TemplateView):
    template_name = "dashboard/owner.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        week_ago = today - timedelta(days=6)
        prev_week_start = today - timedelta(days=13)
        prev_week_end = today - timedelta(days=7)
        week_ahead = today + timedelta(days=6)

        orders = Order.objects.exclude(status=Order.Status.CANCELLED)
        orders_today = orders.filter(placed_at__date=today)
        orders_week = orders.filter(placed_at__date__gte=week_ago)
        orders_prev_week = orders.filter(
            placed_at__date__gte=prev_week_start,
            placed_at__date__lte=prev_week_end,
        )

        revenue_today = orders_today.aggregate(t=Sum("total"))["t"] or Decimal("0")
        revenue_week = orders_week.aggregate(t=Sum("total"))["t"] or Decimal("0")
        revenue_prev_week = (
            orders_prev_week.aggregate(t=Sum("total"))["t"] or Decimal("0")
        )
        orders_today_count = orders_today.count()
        orders_week_count = orders_week.count()
        orders_prev_week_count = orders_prev_week.count()

        daily = _with_bar_pct(
            _fill_daily_series(
                list(
                    orders_week.annotate(day=TruncDate("placed_at"))
                    .values("day")
                    .annotate(count=Count("id"), revenue=Sum("total"))
                    .order_by("day")
                ),
                week_ago,
                today,
            ),
            key="revenue",
        )
        by_fulfillment = _with_share(_labeled_fulfillment_rows(orders_week))
        by_payment = _with_share(_labeled_payment_rows(orders_week))
        delivery_by_payment = _with_share(
            _labeled_payment_rows(
                orders_week.filter(fulfillment_type=Order.FulfillmentType.DELIVERY)
            )
        )

        top_dishes = _with_bar_pct(
            list(
                OrderItem.objects.filter(order__placed_at__date__gte=week_ago)
                .exclude(order__status=Order.Status.CANCELLED)
                .values("food_name")
                .annotate(qty=Sum("quantity"), revenue=Sum("line_total"))
                .order_by("-qty")[:8]
            ),
            key="qty",
        )
        unavailable = Food.objects.filter(is_available=False).order_by("name")[:20]
        negative_reviews = Review.objects.filter(sentiment="negative").select_related(
            "food", "user"
        )[:6]

        bookings_today_qs = Booking.objects.filter(booking_date=today).exclude(
            status__in=(Booking.Status.CANCELLED, Booking.Status.REJECTED)
        )
        bookings_next_7d_qs = Booking.objects.filter(
            booking_date__gte=today,
            booking_date__lte=week_ahead,
            status__in=(Booking.Status.PENDING, Booking.Status.APPROVED),
        )
        pending_bookings = Booking.objects.filter(status=Booking.Status.PENDING).count()
        bookings_by_status = _with_share(
            _labeled_booking_status_rows(
                Booking.objects.filter(
                    booking_date__gte=today,
                    booking_date__lte=week_ahead,
                )
            )
        )

        avg_order_today = (
            (revenue_today / orders_today_count).quantize(Decimal("0.01"))
            if orders_today_count
            else Decimal("0")
        )
        avg_order_week = (
            (revenue_week / orders_week_count).quantize(Decimal("0.01"))
            if orders_week_count
            else Decimal("0")
        )

        context.update(
            {
                "dashboard_today": today,
                "dashboard_now": timezone.localtime(),
                "revenue_today": revenue_today,
                "orders_today": orders_today_count,
                "revenue_week": revenue_week,
                "orders_week": orders_week_count,
                "avg_order_today": avg_order_today,
                "avg_order_week": avg_order_week,
                "revenue_week_delta": _pct_change(revenue_week, revenue_prev_week),
                "orders_week_delta": _pct_change(
                    orders_week_count, orders_prev_week_count
                ),
                "daily": daily,
                "by_fulfillment": by_fulfillment,
                "by_payment": by_payment,
                "delivery_by_payment": delivery_by_payment,
                "top_dishes": top_dishes,
                "unavailable": unavailable,
                "negative_reviews": negative_reviews,
                "repeat_customers": (
                    orders_week.values("user")
                    .exclude(user=None)
                    .annotate(c=Count("id"))
                    .filter(c__gte=2)
                    .count()
                ),
                "bookings_today": bookings_today_qs.count(),
                "bookings_next_7d": bookings_next_7d_qs.count(),
                "pending_bookings": pending_bookings,
                "bookings_by_status": bookings_by_status,
            }
        )
        return context


class InventoryToggleView(ManagerRequiredMixin, View):
    def post(self, request, pk):
        food = get_object_or_404(Food, pk=pk)
        food.is_available = not food.is_available
        food.save(update_fields=["is_available", "updated_at"])
        return redirect("dashboard:owner")


class InventoryBoardView(ManagerRequiredMixin, TemplateView):
    template_name = "dashboard/inventory.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["foods"] = Food.objects.select_related("category").order_by(
            "category__sort_order", "name"
        )
        return context


class QRTablesView(ManagerRequiredMixin, TemplateView):
    template_name = "dashboard/qr_tables.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["tables"] = DiningTable.objects.filter(is_active=True)
        return context
