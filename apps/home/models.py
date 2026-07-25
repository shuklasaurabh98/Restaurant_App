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


class Branch(models.Model):
    """Multi-branch / franchise location."""

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    address = models.TextField()
    phone = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=80, default="Pratapgarh")
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "name"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.is_default:
            Branch.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class BlogPost(models.Model):
    """Editable blog/CMS posts (replaces static blog_data for new content)."""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    excerpt = models.CharField(max_length=300, blank=True)
    body = models.TextField()
    cover_image = models.CharField(max_length=255, blank=True)
    is_published = models.BooleanField(default=True)
    published_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title
