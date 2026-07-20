"""Menu listing, detail, reviews, wishlist."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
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
        q = self.request.GET.get("q", "").strip()

        if category:
            qs = qs.filter(category__slug=category)
        if diet in {"veg", "non_veg", "egg"}:
            qs = qs.filter(diet_type=diet)
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(description__icontains=q)
                | Q(tags__icontains=q)
            )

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
        context["categories"] = Category.objects.filter(is_active=True)
        context["active_category"] = self.request.GET.get("category", "")
        context["active_diet"] = self.request.GET.get("diet", "")
        context["active_sort"] = self.request.GET.get("sort", "default")
        context["search_q"] = self.request.GET.get("q", "")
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
        return context


class AddReviewView(LoginRequiredMixin, View):
    def post(self, request, slug):
        food = get_object_or_404(Food, slug=slug, is_available=True)
        form = ReviewForm(request.POST)
        if form.is_valid():
            review, _ = Review.objects.update_or_create(
                food=food,
                user=request.user,
                defaults={
                    "rating": form.cleaned_data["rating"],
                    "comment": form.cleaned_data["comment"],
                    "is_approved": True,
                },
            )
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
