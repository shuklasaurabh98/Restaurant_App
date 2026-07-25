"""Menu catalog models."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    description = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Food(models.Model):
    class DietType(models.TextChoices):
        VEG = "veg", _("Veg")
        NON_VEG = "non_veg", _("Non-Veg")
        EGG = "egg", _("Egg")

    class SpicyLevel(models.TextChoices):
        NONE = "none", _("Not spicy")
        MILD = "mild", _("Mild")
        MEDIUM = "medium", _("Medium")
        HOT = "hot", _("Hot")

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="foods",
    )
    name = models.CharField(max_length=150)
    name_hi = models.CharField(max_length=150, blank=True, help_text="Hindi dish name")
    slug = models.SlugField(max_length=170, unique=True)
    description = models.TextField(blank=True)
    description_hi = models.TextField(blank=True, help_text="Hindi description")
    ingredients = models.TextField(blank=True)
    allergens = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated: gluten, dairy, nuts, soy, egg, shellfish",
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Discount percentage (0–100)",
    )
    image = models.ImageField(upload_to="menu/%Y/%m/", blank=True, null=True)
    image_static = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional static path under static/, e.g. images/gallery/dish-pizza.jpg",
    )
    video_url = models.URLField(
        blank=True,
        help_text="Optional short reel / YouTube embed URL for video menu",
    )
    diet_type = models.CharField(
        max_length=20,
        choices=DietType.choices,
        default=DietType.VEG,
    )
    spicy_level = models.CharField(
        max_length=20,
        choices=SpicyLevel.choices,
        default=SpicyLevel.NONE,
    )
    calories = models.PositiveIntegerField(null=True, blank=True)
    preparation_time = models.PositiveIntegerField(
        default=20,
        help_text="Minutes",
    )
    is_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    is_popular = models.BooleanField(default=False)
    is_todays_special = models.BooleanField(default=False)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("4.50"))
    reviews_count = models.PositiveIntegerField(default=0)
    tags = models.CharField(max_length=255, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category__sort_order", "sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            n = 1
            while Food.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def discounted_price(self) -> Decimal:
        if self.discount and self.discount > 0:
            return (self.price * (Decimal("100") - self.discount) / Decimal("100")).quantize(
                Decimal("0.01")
            )
        return self.price

    @property
    def is_veg(self) -> bool:
        return self.diet_type == self.DietType.VEG

    @property
    def allergen_list(self) -> list[str]:
        if not self.allergens:
            return []
        return [a.strip() for a in self.allergens.split(",") if a.strip()]

    def localized_name(self, lang: str = "en") -> str:
        if lang.startswith("hi") and self.name_hi:
            return self.name_hi
        return self.name

    def localized_description(self, lang: str = "en") -> str:
        if lang.startswith("hi") and self.description_hi:
            return self.description_hi
        return self.description

    def get_absolute_url(self):
        return reverse("menu:detail", kwargs={"slug": self.slug})

    def refresh_rating(self):
        agg = self.reviews.filter(is_approved=True).aggregate(
            avg=models.Avg("rating"),
            count=models.Count("id"),
        )
        avg = agg["avg"]
        if avg is None:
            self.rating = Decimal("0.00")
        else:
            self.rating = Decimal(str(avg)).quantize(Decimal("0.01"))
        self.reviews_count = agg["count"] or 0
        self.save(update_fields=["rating", "reviews_count", "updated_at"])


class Review(models.Model):
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_reviews",
    )
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField(max_length=800)
    photo = models.ImageField(upload_to="reviews/%Y/%m/", blank=True, null=True)
    is_approved = models.BooleanField(default=True)
    owner_reply = models.TextField(blank=True)
    sentiment = models.CharField(
        max_length=20,
        blank=True,
        help_text="positive / neutral / negative (AI-assisted)",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = [("food", "user")]

    def __str__(self):
        return f"{self.food.name} — {self.rating}★ by {self.user}"


class WishlistItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name="wishlisted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "food")]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} ♥ {self.food}"
