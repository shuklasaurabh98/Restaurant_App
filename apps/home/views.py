"""Home and marketing views."""

from django.conf import settings
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.db.models import Avg, Count
from django.views.generic import ListView, TemplateView
from urllib.parse import quote_plus

from apps.menu.models import Food, Review
from apps.menu.recommendations import recommended_for_user, time_of_day_label
from apps.orders.models import FlashDeal

from .gallery_data import GALLERY_IMAGES
from .blog_data import BLOG_POSTS
from .models import BlogPost, Branch, GalleryImage, NewsletterSubscriber


class HomeView(TemplateView):
    template_name = "home/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        featured = list(
            Food.objects.filter(is_available=True, is_featured=True)
            .select_related("category")
            .order_by("-discount", "-rating")[:3]
        )
        if len(featured) < 3:
            extra = list(
                Food.objects.filter(is_available=True, is_popular=True)
                .exclude(pk__in=[f.pk for f in featured])
                .select_related("category")[: 3 - len(featured)]
            )
            featured.extend(extra)
        todays_special = (
            Food.objects.filter(is_available=True, is_todays_special=True)
            .select_related("category")
            .order_by("-discount")
            .first()
            or Food.objects.filter(is_available=True, discount__gt=0)
            .order_by("-discount")
            .first()
        )
        home_offers = list(
            Food.objects.filter(is_available=True, discount__gt=0)
            .select_related("category")
            .order_by("-discount", "-is_popular")[:3]
        )
        db_gallery = list(
            GalleryImage.objects.filter(is_active=True, category="dining")[:4]
        )
        if db_gallery:
            home_gallery = [
                {"src": g.image_static or (g.image.url if g.image else ""), "alt": g.alt_text or g.title}
                for g in db_gallery
            ]
        else:
            home_gallery = [img for img in GALLERY_IMAGES if img["category"] == "dining"][:4]

        testimonials = list(
            Review.objects.filter(is_approved=True)
            .select_related("user", "food")
            .order_by("-created_at")[:3]
        )
        flash = (
            FlashDeal.objects.filter(is_active=True)
            .order_by("ends_at")
            .first()
        )
        if flash and not flash.is_live:
            flash = None
        context.update(
            {
                "home_gallery": home_gallery,
                "featured_foods": featured,
                "todays_special": todays_special,
                "home_offers": home_offers,
                "testimonials": testimonials,
                "map_query": quote_plus(getattr(settings, "SITE_ADDRESS", "")),
                "recommended_foods": recommended_for_user(self.request.user, limit=6),
                "daypart": time_of_day_label(),
                "flash_deal": flash,
                "branches": Branch.objects.filter(is_active=True)[:6],
            }
        )
        return context


class NewsletterSubscribeView(View):
    def post(self, request):
        email = (request.POST.get("email") or "").strip().lower()
        next_url = request.POST.get("next") or "/"
        if not email or "@" not in email:
            messages.error(request, "Please enter a valid email.")
            return redirect(next_url)
        obj, created = NewsletterSubscriber.objects.get_or_create(email=email)
        if not created and obj.is_active:
            messages.info(request, "You're already on the list.")
        else:
            obj.is_active = True
            obj.save(update_fields=["is_active"])
            messages.success(request, "Thanks — you're on the table list.")
        return redirect(next_url)


class OffersView(ListView):
    model = Food
    template_name = "home/offers.html"
    context_object_name = "offers"
    paginate_by = 24

    def get_queryset(self):
        return (
            Food.objects.filter(is_available=True, discount__gt=0)
            .select_related("category")
            .order_by("-discount", "-is_popular", "name")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = list(self.get_queryset())
        context["offer_count"] = len(qs)
        context["top_offers"] = qs[:3]
        context["promos"] = [
            {"label": "Up to 20% off", "blurb": "Garlic Bread, Mojito, Chilli Chicken & more", "icon": "bi-fire"},
            {"label": "Combo savings", "blurb": "Family Feast & Couple Special from 12% off", "icon": "bi-people"},
            {"label": "Order online", "blurb": "Discount applies automatically at checkout", "icon": "bi-bag-check"},
        ]
        return context


class ReviewsView(ListView):
    """Public guest reviews — ratings, filters, and featured feedback."""

    template_name = "home/reviews.html"
    context_object_name = "reviews"
    paginate_by = 12

    def get_queryset(self):
        qs = (
            Review.objects.filter(is_approved=True)
            .select_related("user", "food", "food__category")
            .order_by("-rating", "-created_at")
        )
        rating = self.request.GET.get("rating", "").strip()
        if rating in {"5", "4", "3", "2", "1"}:
            qs = qs.filter(rating=int(rating))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        approved = Review.objects.filter(is_approved=True)
        agg = approved.aggregate(avg=Avg("rating"), total=Count("id"))
        total = agg["total"] or 0
        avg = agg["avg"]
        five_star = approved.filter(rating=5).count() if total else 0
        recommend_pct = round((five_star / total) * 100) if total else 98

        context.update(
            {
                "stats": {
                    "total": total,
                    "average": f"{avg:.1f}" if avg else "4.8",
                    "five_star": five_star,
                    "recommend_pct": recommend_pct,
                },
                "featured_reviews": list(
                    approved.select_related("user", "food")
                    .filter(rating__gte=4)
                    .order_by("-rating", "-created_at")[:3]
                ),
                "active_rating": self.request.GET.get("rating", ""),
                "rating_filters": [
                    {"value": "", "label": "All reviews"},
                    {"value": "5", "label": "5 stars"},
                    {"value": "4", "label": "4 stars"},
                    {"value": "3", "label": "3 stars"},
                ],
                "highlights": [
                    {
                        "icon": "bi-heart-fill",
                        "title": "Family hospitality",
                        "blurb": "Guests praise our warm service and generous portions.",
                    },
                    {
                        "icon": "bi-fire",
                        "title": "Signature flavours",
                        "blurb": "Butter chicken, biryani, and tandoor favourites lead the praise.",
                    },
                    {
                        "icon": "bi-calendar-check",
                        "title": "Celebrations welcome",
                        "blurb": "Birthdays, anniversaries, and weekend dinners done right.",
                    },
                ],
            }
        )
        return context


class GalleryView(TemplateView):
    template_name = "home/gallery.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.request.GET.get("category", "all")
        db_images = GalleryImage.objects.filter(is_active=True)
        if category in {"dining", "dishes"}:
            db_images = db_images.filter(category=category)
        db_images = list(db_images)
        if db_images:
            images = [
                {
                    "src": (g.image.url if g.image else g.image_static),
                    "title": g.title,
                    "category": g.category,
                    "alt": g.alt_text or g.title,
                    "is_media": bool(g.image),
                }
                for g in db_images
            ]
        else:
            images = GALLERY_IMAGES
            if category in {"dining", "dishes"}:
                images = [img for img in images if img["category"] == category]
            for img in images:
                img["is_media"] = False
        context["gallery_images"] = images
        context["active_category"] = category
        return context


class ComingSoonView(TemplateView):
    template_name = "home/coming_soon.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.kwargs.get("page_title", "Coming Soon")
        context["page_blurb"] = self.kwargs.get(
            "page_blurb",
            "This section is under construction and will arrive in a later phase.",
        )
        return context


class AboutView(TemplateView):
    template_name = "home/about.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dining = [img for img in GALLERY_IMAGES if img["category"] == "dining"][:4]
        context["about_gallery"] = dining
        context["milestones"] = [
            {"year": "2014", "label": "Opened our first dining room"},
            {"year": "2018", "label": "Expanded the family kitchen & tandoor"},
            {"year": "2022", "label": "Launched online ordering"},
            {"year": "2026", "label": "Serving Pratapgarh with love every day"},
        ]
        context["why_us"] = [
            {"title": "Family recipes", "blurb": "Dishes passed down and plated with care."},
            {"title": "Warm hospitality", "blurb": "A room that remembers your name."},
            {"title": "Honest ingredients", "blurb": "Seasonal produce and day-fresh breads."},
        ]
        return context


class TermsView(TemplateView):
    template_name = "home/terms.html"


class PrivacyView(TemplateView):
    template_name = "home/privacy.html"


class BlogIndexView(TemplateView):
    template_name = "home/blog_index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        db_posts = list(
            BlogPost.objects.filter(is_published=True).values(
                "title", "slug", "excerpt", "body", "cover_image", "published_at"
            )[:30]
        )
        # Prefer CMS posts; fall back to static data for empty DB
        context["posts"] = db_posts or BLOG_POSTS
        return context


class BlogPostView(TemplateView):
    template_name = "home/blog_post.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        slug = self.kwargs.get("slug")
        db_post = BlogPost.objects.filter(slug=slug, is_published=True).first()
        if db_post:
            context["post"] = {
                "title": db_post.title,
                "slug": db_post.slug,
                "excerpt": db_post.excerpt,
                "body": db_post.body,
                "cover": db_post.cover_image,
                "published_at": db_post.published_at,
            }
            return context
        post = next((p for p in BLOG_POSTS if p["slug"] == slug), None)
        if not post:
            raise Http404("Blog post not found.")
        context["post"] = post
        return context


class FAQView(TemplateView):
    template_name = "home/faq.html"


class TableQROrderView(TemplateView):
    """Scan table QR → session dine-in → menu."""

    template_name = "orders/table_order.html"

    def get(self, request, token, *args, **kwargs):
        from apps.bookings.models import DiningTable

        table = get_object_or_404(DiningTable, qr_token=token, is_active=True)
        request.session["dine_in_table_id"] = table.id
        request.session["dine_in_table_number"] = table.number
        self.table = table
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["table"] = self.table
        context["foods"] = (
            Food.objects.filter(is_available=True)
            .select_related("category")
            .order_by("category__sort_order", "name")[:48]
        )
        return context


def api_menu(request):
    branch_slug = request.GET.get("branch")
    foods = (
        Food.objects.filter(is_available=True)
        .select_related("category")
        .order_by("category__sort_order", "sort_order", "name")
    )
    data = [
        {
            "id": f.id,
            "name": f.name,
            "name_hi": f.name_hi,
            "slug": f.slug,
            "category": f.category.name,
            "price": str(f.price),
            "discount": str(f.discount),
            "discounted_price": str(f.discounted_price),
            "diet_type": f.diet_type,
            "spicy_level": f.spicy_level,
            "allergens": f.allergen_list,
            "calories": f.calories,
            "rating": str(f.rating),
            "reviews_count": f.reviews_count,
            "image_static": f.image_static,
            "video_url": f.video_url,
            "preparation_time": f.preparation_time,
            "branch": branch_slug or "default",
        }
        for f in foods
    ]
    return JsonResponse({"items": data, "count": len(data)})


def api_reviews(request):
    reviews = (
        Review.objects.filter(is_approved=True)
        .select_related("user", "food", "food__category")
        .order_by("-created_at")[:50]
    )
    data = [
        {
            "id": r.id,
            "food": {"slug": r.food.slug, "name": r.food.name},
            "rating": r.rating,
            "comment": r.comment,
            "sentiment": r.sentiment,
            "photo": r.photo.url if r.photo else "",
            "user": {"display": r.user.get_full_name() or r.user.email},
            "created_at": r.created_at.isoformat(),
        }
        for r in reviews
    ]
    return JsonResponse({"reviews": data})


def api_branches(request):
    branches = Branch.objects.filter(is_active=True)
    return JsonResponse(
        {
            "branches": [
                {
                    "id": b.id,
                    "name": b.name,
                    "slug": b.slug,
                    "address": b.address,
                    "city": b.city,
                    "phone": b.phone,
                    "is_default": b.is_default,
                }
                for b in branches
            ]
        }
    )


def api_orders_mine(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Authentication required"}, status=401)
    from apps.orders.models import Order

    orders = Order.objects.filter(user=request.user).prefetch_related("items")[:30]
    return JsonResponse(
        {
            "orders": [
                {
                    "order_number": o.order_number,
                    "status": o.status,
                    "total": str(o.total),
                    "placed_at": o.placed_at.isoformat(),
                    "items": [
                        {"name": i.food_name, "qty": i.quantity, "line_total": str(i.line_total)}
                        for i in o.items.all()
                    ],
                }
                for o in orders
            ]
        }
    )
