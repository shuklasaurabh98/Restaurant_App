"""Recommendation helpers for personalized home / reorder."""

from __future__ import annotations

from datetime import time

from django.db.models import Count, Sum
from django.utils import timezone

from apps.menu.models import Food
from apps.orders.models import Order, OrderItem


def time_of_day_label(now=None) -> str:
    now = now or timezone.localtime()
    t = now.time()
    if t < time(11, 0):
        return "breakfast"
    if t < time(16, 0):
        return "lunch"
    if t < time(21, 0):
        return "dinner"
    return "late_night"


def recommended_for_user(user, limit: int = 6):
    """Prefer dishes the user ordered before, else popular for time of day."""
    qs = Food.objects.filter(is_available=True).select_related("category")
    if user and user.is_authenticated:
        past = (
            OrderItem.objects.filter(order__user=user)
            .exclude(order__status=Order.Status.CANCELLED)
            .values("food_id")
            .annotate(times=Count("id"), qty=Sum("quantity"))
            .order_by("-times", "-qty")[:limit]
        )
        ids = [row["food_id"] for row in past if row["food_id"]]
        if ids:
            foods = list(qs.filter(id__in=ids))
            foods.sort(key=lambda f: ids.index(f.id))
            return foods

    slot = time_of_day_label()
    if slot == "breakfast":
        from django.db.models import Q

        qs = Food.objects.filter(is_available=True).filter(
            Q(category__name__icontains="drink") | Q(tags__icontains="breakfast") | Q(is_popular=True)
        )
    elif slot in ("lunch", "dinner"):
        from django.db.models import Q

        qs = Food.objects.filter(is_available=True).filter(
            Q(is_popular=True) | Q(is_featured=True)
        )
    return list(qs.select_related("category").distinct().order_by("-rating", "-is_popular")[:limit])


def people_also_ordered(food: Food, limit: int = 4):
    order_ids = OrderItem.objects.filter(food=food).values_list("order_id", flat=True)[:200]
    related = (
        OrderItem.objects.filter(order_id__in=order_ids)
        .exclude(food=food)
        .values("food_id")
        .annotate(c=Count("id"))
        .order_by("-c")[:limit]
    )
    ids = [r["food_id"] for r in related]
    return list(Food.objects.filter(id__in=ids, is_available=True))
