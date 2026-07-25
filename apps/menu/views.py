"""Menu listing, detail, reviews, wishlist."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import DetailView, ListView

from .forms import ReviewForm
from .models import Category, Food, Review, WishlistItem


class MenuListView(ListView):
    model = Food
    template_name = "menu/menu_list.html"
    context_object_name = "foods"
    paginate_by = 24

    def get_queryset(self):
        qs = (
            Food.objects.filter(is_available=True, category__is_active=True)
            .select_related("category")
        )
        category = self.request.GET.get("category")
        diet = self.request.GET.get("diet")
        allergen = self.request.GET.get("allergen", "").strip().lower()
        spice = self.request.GET.get("spice", "").strip()
        q = self.request.GET.get("q", "").strip()

        # Text searches the whole menu — don't keep a stuck category narrowing results.
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(name_hi__icontains=q)
                | Q(description__icontains=q)
                | Q(tags__icontains=q)
                | Q(category__name__icontains=q)
            )
        elif category:
            qs = qs.filter(category__slug=category)

        if diet in {"veg", "non_veg", "egg"}:
            qs = qs.filter(diet_type=diet)
        if allergen:
            qs = qs.exclude(allergens__icontains=allergen)
        if spice in {"none", "mild", "medium", "hot"}:
            qs = qs.filter(spicy_level=spice)

        sort = self.request.GET.get("sort", "default")
        if sort == "price_asc":
            qs = qs.order_by("price")
        elif sort == "price_desc":
            qs = qs.order_by("-price")
        elif sort == "rating":
            qs = qs.order_by("-rating", "-reviews_count")
        elif sort == "name":
            qs = qs.order_by("name")
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get("q", "").strip()
        context["categories"] = Category.objects.filter(is_active=True)
        # When searching, don't keep category chip active (search is site-wide).
        context["active_category"] = "" if q else self.request.GET.get("category", "")
        context["active_diet"] = self.request.GET.get("diet", "")
        context["active_sort"] = self.request.GET.get("sort", "default")
        context["search_q"] = q
        context["active_allergen"] = self.request.GET.get("allergen", "")
        context["active_spice"] = self.request.GET.get("spice", "")
        context["has_menu_filters"] = bool(
            q
            or context["active_category"]
            or context["active_diet"]
            or context["active_allergen"]
            or context["active_spice"]
            or (context["active_sort"] and context["active_sort"] != "default")
        )
        from apps.orders.models import FlashDeal

        flash = FlashDeal.objects.filter(is_active=True).order_by("ends_at").first()
        context["flash_deal"] = flash if flash and flash.is_live else None
        return context


class MenuDetailView(DetailView):
    model = Food
    template_name = "menu/menu_detail.html"
    context_object_name = "food"
    slug_field = "slug"

    def get_queryset(self):
        return Food.objects.filter(is_available=True).select_related("category")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reviews = self.object.reviews.filter(is_approved=True).select_related("user")
        context["reviews"] = reviews[:20]
        context["review_form"] = ReviewForm()
        context["in_wishlist"] = False
        if self.request.user.is_authenticated:
            context["in_wishlist"] = WishlistItem.objects.filter(
                user=self.request.user, food=self.object
            ).exists()
        from .recommendations import people_also_ordered

        context["also_ordered"] = people_also_ordered(self.object)
        return context


class MenuAssistantAPIView(View):
    def post(self, request):
        import json

        try:
            payload = json.loads(request.body.decode() or "{}")
        except json.JSONDecodeError:
            payload = {}
        query = payload.get("query") or request.POST.get("query", "")
        from .assistant import suggest_dishes

        return JsonResponse(suggest_dishes(query))


class AddReviewView(LoginRequiredMixin, View):
    def post(self, request, slug):
        food = get_object_or_404(Food, slug=slug, is_available=True)
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            rating = form.cleaned_data["rating"]
            comment = form.cleaned_data["comment"]
            sentiment = "positive" if rating >= 4 else ("negative" if rating <= 2 else "neutral")
            defaults = {
                "rating": rating,
                "comment": comment,
                "is_approved": True,
                "sentiment": sentiment,
            }
            if request.FILES.get("photo"):
                defaults["photo"] = request.FILES["photo"]
            review, _ = Review.objects.update_or_create(
                food=food,
                user=request.user,
                defaults=defaults,
            )
            # Simple AI-style owner reply draft for negative reviews
            if sentiment == "negative" and not review.owner_reply:
                review.owner_reply = (
                    f"Thank you for your feedback, {request.user.display_name}. "
                    "We’re sorry this didn’t meet expectations — our manager will follow up."
                )
                review.save(update_fields=["owner_reply"])
            food.refresh_rating()
            messages.success(request, "Thanks for your review!")
        else:
            messages.error(request, "Please enter a rating and comment.")
        return redirect("menu:detail", slug=slug)


class ToggleWishlistView(LoginRequiredMixin, View):
    def post(self, request, slug):
        food = get_object_or_404(Food, slug=slug, is_available=True)
        item = WishlistItem.objects.filter(user=request.user, food=food).first()
        if item:
            item.delete()
            messages.info(request, "Removed from wishlist.")
        else:
            WishlistItem.objects.create(user=request.user, food=food)
            messages.success(request, "Saved to wishlist.")
        return redirect(request.POST.get("next") or food.get_absolute_url())


class WishlistView(LoginRequiredMixin, ListView):
    template_name = "menu/wishlist.html"
    context_object_name = "items"

    def get_queryset(self):
        return WishlistItem.objects.filter(user=self.request.user).select_related(
            "food", "food__category"
        )
