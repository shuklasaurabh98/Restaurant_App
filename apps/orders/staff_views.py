"""Staff kitchen / booking operations dashboard."""

from datetime import timedelta

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Sum
from django.db.models.functions import ExtractHour
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from apps.bookings.models import Booking
from apps.bookings.services import BookingService
from apps.orders.models import Order, OrderItem
from apps.orders.services import OrderService


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser


class KitchenDashboardView(StaffRequiredMixin, TemplateView):
    template_name = "staff/kitchen.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        active = (
            Order.objects.exclude(
                status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED]
            )
            .prefetch_related("items")
            .order_by("placed_at")
        )
        today = timezone.localdate()
        bookings = Booking.objects.filter(
            booking_date__gte=today,
            booking_date__lte=today + timedelta(days=7),
        ).exclude(status=Booking.Status.CANCELLED).order_by("booking_date", "booking_time")[:40]
        context["active_orders"] = active[:50]
        context["orders_preparing"] = active.filter(status=Order.Status.PREPARING)[:50]
        context["orders_out_for_delivery"] = active.filter(
            status=Order.Status.OUT_FOR_DELIVERY
        )[:50]
        context["orders_other"] = active.exclude(
            status__in=[Order.Status.PREPARING, Order.Status.OUT_FOR_DELIVERY]
        )[:50]
        context["upcoming_bookings"] = bookings
        context["stats"] = {
            "preparing": Order.objects.filter(status=Order.Status.PREPARING).count(),
            "out": Order.objects.filter(status=Order.Status.OUT_FOR_DELIVERY).count(),
            "pending_bookings": Booking.objects.filter(status=Booking.Status.PENDING).count(),
        }

        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=7)

        orders_today = Order.objects.filter(
            placed_at__date=today
        ).exclude(status=Order.Status.CANCELLED)
        orders_week = Order.objects.filter(
            placed_at__date__gte=week_start,
            placed_at__date__lt=week_end,
        ).exclude(status=Order.Status.CANCELLED)

        bookings_next_7d = Booking.objects.filter(
            booking_date__gte=today,
            booking_date__lt=week_end,
        ).exclude(status=Booking.Status.CANCELLED).count()

        revenue_today = orders_today.aggregate(total=Sum("total"))["total"] or 0

        popular_dishes_qs = (
            OrderItem.objects.filter(
                order__placed_at__date__gte=week_start,
                order__placed_at__date__lt=week_end,
                order__status__in=[s[0] for s in Order.Status.choices if s[0] != Order.Status.CANCELLED],
            )
            .values("food_name")
            .annotate(quantity_sum=Sum("quantity"))
            .order_by("-quantity_sum")[:5]
        )

        popular_dishes = [
            {"food_name": row["food_name"], "quantity_sum": row["quantity_sum"]}
            for row in popular_dishes_qs
        ]

        peak_hours_qs = (
            orders_today.annotate(hour=ExtractHour("placed_at"))
            .values("hour")
            .annotate(order_count=Count("id"))
            .order_by("-order_count")[:6]
        )
        peak_hours = [{"hour": row["hour"], "order_count": row["order_count"]} for row in peak_hours_qs]

        orders_week_count = orders_week.count()
        booking_to_orders_pct = (
            round((bookings_next_7d / orders_week_count) * 100, 1)
            if orders_week_count
            else 0
        )

        context["analytics"] = {
            "revenue_today": revenue_today,
            "orders_today": orders_today.count(),
            "popular_dishes": popular_dishes,
            "peak_hours": peak_hours,
            "bookings_next_7d": bookings_next_7d,
            "orders_next_7d": orders_week_count,
            "booking_to_orders_pct": booking_to_orders_pct,
        }

        # Booking calendar: next 7 days x time slots
        time_slots = Booking.TIME_SLOTS
        days = [today + timedelta(days=i) for i in range(7)]
        week_bookings = list(
            Booking.objects.filter(
                booking_date__gte=today,
                booking_date__lt=week_end,
            )
            .exclude(status=Booking.Status.CANCELLED)
            .order_by("booking_time", "booking_number")
        )
        booking_map: dict[tuple[object, object], list[Booking]] = {}
        for b in week_bookings:
            booking_map.setdefault((b.booking_date, b.booking_time), []).append(b)

        calendar_rows = []
        for slot_time, label in time_slots:
            cells = []
            for day in days:
                cells.append(
                    {
                        "date": day,
                        "bookings": booking_map.get((day, slot_time), []),
                    }
                )
            calendar_rows.append({"slot_time": slot_time, "slot_label": label, "cells": cells})

        context["calendar_days"] = days
        context["calendar_rows"] = calendar_rows
        return context


class StaffOrderStatusView(StaffRequiredMixin, View):
    def post(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number)
        status = request.POST.get("status")
        allowed = {c[0] for c in Order.Status.choices}
        if status in allowed:
            OrderService.update_status(order, status, notify=True)
        return redirect("staff:kitchen")


class StaffBookingStatusView(StaffRequiredMixin, View):
    def post(self, request, booking_number):
        booking = get_object_or_404(Booking, booking_number=booking_number)
        action = request.POST.get("action")
        if action == "approve":
            BookingService.update_status(booking, Booking.Status.APPROVED)
        elif action == "reject":
            BookingService.update_status(booking, Booking.Status.REJECTED)
        return redirect("staff:kitchen")
