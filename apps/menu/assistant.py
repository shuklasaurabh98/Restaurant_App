"""Rule-based menu assistant (no external API required)."""

from __future__ import annotations

import re
from decimal import Decimal

from django.db.models import Q

from apps.menu.models import Food


def _budget(text: str) -> Decimal | None:
    m = re.search(r"(?:under|below|max|upto|up to|₹|rs\.?)\s*(\d{2,5})", text, re.I)
    if m:
        return Decimal(m.group(1))
    m = re.search(r"(\d{2,5})\s*(?:rs|rupees|₹)", text, re.I)
    if m:
        return Decimal(m.group(1))
    return None


def suggest_dishes(query: str, limit: int = 5) -> dict:
    q = (query or "").strip().lower()
    foods = Food.objects.filter(is_available=True).select_related("category")

    if any(w in q for w in ("veg", "vegetarian", "pure veg")) and "non" not in q:
        foods = foods.filter(diet_type=Food.DietType.VEG)
    if any(w in q for w in ("non veg", "non-veg", "chicken", "mutton", "nonveg")):
        foods = foods.filter(diet_type=Food.DietType.NON_VEG)
    if re.search(r"\begg\b", q):
        foods = foods.filter(diet_type=Food.DietType.EGG)
    if any(w in q for w in ("spicy", "hot", "chilli", "chili")):
        foods = foods.filter(spicy_level__in=[Food.SpicyLevel.MEDIUM, Food.SpicyLevel.HOT])
    if any(w in q for w in ("mild", "less spicy")):
        foods = foods.filter(spicy_level__in=[Food.SpicyLevel.NONE, Food.SpicyLevel.MILD])
    if "gluten" in q:
        foods = foods.exclude(allergens__icontains="gluten")
    if "dairy" in q or "lactose" in q:
        foods = foods.exclude(allergens__icontains="dairy")

    token_q = Q()
    for token in ("pizza", "burger", "biryani", "pasta", "dessert", "soup", "noodles", "thali", "combo"):
        if token in q:
            token_q |= Q(name__icontains=token) | Q(category__name__icontains=token)
    if token_q:
        foods = foods.filter(token_q)

    budget = _budget(q)
    results = []
    for food in foods.distinct().order_by("-is_popular", "-rating", "price")[:40]:
        price = food.discounted_price
        if budget is not None and price > budget:
            continue
        results.append(
            {
                "name": food.name,
                "slug": food.slug,
                "price": str(price),
                "diet": food.get_diet_type_display(),
                "url": food.get_absolute_url(),
            }
        )
        if len(results) >= limit:
            break

    if not results:
        reply = (
            "I couldn’t find a perfect match. Try: “spicy veg under 300”, "
            "“chicken biryani”, or “gluten-free pasta”."
        )
    else:
        lines = [f"• {r['name']} — ₹{r['price']} ({r['diet']})" for r in results]
        reply = "Here’s what I’d pick for you:\n" + "\n".join(lines)

    return {"reply": reply, "dishes": results}
