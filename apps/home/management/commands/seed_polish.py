"""Seed coupons, gallery rows, and sample reviews for polish features."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.home.gallery_data import GALLERY_IMAGES
from apps.home.models import GalleryImage
from apps.menu.models import Food, Review
from apps.orders.models import Coupon

User = get_user_model()

SAMPLE_REVIEWS = [
    ("butter-chicken", 5, "Best butter chicken in town. Rich gravy, tender chicken."),
    ("paneer-tikka", 5, "Perfectly charred and served hot with mint chutney."),
    ("margherita-pizza", 4, "Simple, fresh basil, great crust. Will order again."),
    ("chicken-biryani", 5, "Fragrant and generous portions — family favourite."),
    ("veg-meal-combo", 4, "Great value for a complete meal."),
]

GUEST_REVIEWS = [
    ("ananya@example.com", "Ananya", "R", "chicken-biryani", 5,
     "Every course felt intentional. The room is calm, the naan arrives warm, and service never rushes you."),
    ("kabir@example.com", "Kabir", "M", "butter-chicken", 5,
     "Best butter chicken in Pratapgarh. We booked again before we left the table."),
    ("meera@example.com", "Meera", "S", "couple-special", 5,
     "Warm, family hospitality with generous plates. Perfect for celebrations."),
    ("priya@example.com", "Priya", "V", "paneer-butter-masala", 5,
     "Creamy paneer and soft naan — exactly how my grandmother used to make it at home."),
    ("rohan@example.com", "Rohan", "K", "bbq-chicken-pizza", 5,
     "The BBQ chicken pizza has the perfect smoky edge. Kids finished it before we could take photos."),
    ("sneha@example.com", "Sneha", "P", "family-feast-4", 5,
     "Family Feast fed four of us easily. Starters were crisp, mains were flavourful, and dessert was the highlight."),
    ("arjun@example.com", "Arjun", "T", "chilli-chicken", 5,
     "Spicy chilli chicken with the right kick — not oily, not sweet, just balanced Indo-Chinese done right."),
    ("deepa@example.com", "Deepa", "N", "dal-makhani", 4,
     "Slow-cooked dal with buttery finish. Comfort food on a rainy evening — would pair with garlic naan again."),
    ("vikram@example.com", "Vikram", "S", "tandoori-chicken-half", 5,
     "Char from the tandoor, juicy inside. Mint chutney and onion salad on the side — classic done properly."),
    ("nisha@example.com", "Nisha", "A", "gobi-manchurian", 5,
     "Crispy gobi manchurian that stayed crunchy till the last bite. Great starter for a table of six."),
    ("amit@example.com", "Amit", "J", "chicken-burger", 4,
     "Juicy chicken burger, fresh lettuce, and fries that weren’t soggy. Solid weekday lunch order."),
    ("kavita@example.com", "Kavita", "L", "veg-biryani", 5,
     "Fragrant veg biryani with whole spices — light but satisfying. My vegetarian friends loved it."),
    ("rahul@example.com", "Rahul", "D", "non-veg-meal-combo", 5,
     "Combo plate is excellent value. Butter chicken, rice, salad, and gulab jamun — complete meal in one order."),
    ("ishita@example.com", "Ishita", "M", "lassi-sweet-salted", 5,
     "Thick, creamy lassi — not watered down. Perfect after spicy food — we ordered a second round."),
    ("manish@example.com", "Manish", "G", "chole-bhature", 5,
     "Fluffy bhature and punchy chole — weekend breakfast sorted. Portion size is honest and filling."),
    ("pooja@example.com", "Pooja", "R", "chicken-lasagna", 4,
     "Hearty chicken lasagna with gooey cheese. Different from the usual Indian menu but executed well."),
    ("suresh@example.com", "Suresh", "Y", "grilled-chicken-steak", 5,
     "Herb-marinated steak with mashed potato — felt like a special-occasion plate without the fuss."),
    ("tanvi@example.com", "Tanvi", "H", "margherita-pizza", 5,
     "Wood-oven style crust, fresh basil, and just enough cheese. Simple and absolutely delicious."),
]


class Command(BaseCommand):
    help = "Seed coupons, gallery images, and sample food reviews."

    def handle(self, *args, **options):
        Coupon.objects.update_or_create(
            code="FAMILY10",
            defaults={
                "description": "10% off for family orders",
                "percent_off": Decimal("10.00"),
                "amount_off": Decimal("0.00"),
                "min_order_amount": Decimal("299.00"),
                "is_active": True,
            },
        )
        Coupon.objects.update_or_create(
            code="WELCOME50",
            defaults={
                "description": "₹50 off first orders",
                "percent_off": Decimal("0.00"),
                "amount_off": Decimal("50.00"),
                "min_order_amount": Decimal("199.00"),
                "is_active": True,
            },
        )
        self.stdout.write(self.style.SUCCESS("Coupons ready: FAMILY10, WELCOME50"))

        gallery_created = 0
        for i, img in enumerate(GALLERY_IMAGES):
            _, created = GalleryImage.objects.update_or_create(
                title=img["title"],
                defaults={
                    "alt_text": img.get("alt", img["title"]),
                    "category": img["category"],
                    "image_static": img["src"],
                    "sort_order": i,
                    "is_active": True,
                },
            )
            if created:
                gallery_created += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Gallery: {GalleryImage.objects.count()} images ({gallery_created} new)."
            )
        )

        reviewer, _ = User.objects.get_or_create(
            email="guest.reviewer@example.com",
            defaults={
                "first_name": "Guest",
                "last_name": "Reviewer",
                "is_active": True,
            },
        )
        if not reviewer.has_usable_password():
            reviewer.set_password("reviewer123")
            reviewer.save()

        review_count = 0
        for slug, rating, comment in SAMPLE_REVIEWS:
            food = Food.objects.filter(slug=slug).first()
            if not food:
                continue
            Review.objects.update_or_create(
                food=food,
                user=reviewer,
                defaults={
                    "rating": rating,
                    "comment": comment,
                    "is_approved": True,
                },
            )
            food.refresh_rating()
            review_count += 1

        for email, first, last, slug, rating, comment in GUEST_REVIEWS:
            user, _ = User.objects.get_or_create(
                email=email,
                defaults={"first_name": first, "last_name": last, "is_active": True},
            )
            food = Food.objects.filter(slug=slug).first()
            if not food:
                self.stdout.write(self.style.WARNING(f"Skipped review — food not found: {slug}"))
                continue
            Review.objects.update_or_create(
                food=food,
                user=user,
                defaults={"rating": rating, "comment": comment, "is_approved": True},
            )
            food.refresh_rating()
            review_count += 1

        self.stdout.write(self.style.SUCCESS(f"Reviews seeded/updated: {review_count}"))
