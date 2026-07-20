"""Home marketing models — newsletter, gallery."""

from django.db import models


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email


class GalleryImage(models.Model):
    class Category(models.TextChoices):
        DINING = "dining", "Dining"
        DISHES = "dishes", "Dishes"

    title = models.CharField(max_length=120)
    alt_text = models.CharField(max_length=200, blank=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.DINING,
        db_index=True,
    )
    image = models.ImageField(upload_to="gallery/%Y/%m/", blank=True, null=True)
    image_static = models.CharField(
        max_length=255,
        blank=True,
        help_text="Path under static/, e.g. images/gallery/dining-01.jpg",
    )
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def src(self) -> str:
        if self.image:
            return self.image.url
        return self.image_static
