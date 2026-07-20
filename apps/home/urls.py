"""URL routes for the home and marketing pages."""

from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "home"

urlpatterns = [
    path("", views.HomeView.as_view(), name="index"),
    path("about/", views.AboutView.as_view(), name="about"),
    path("blog/", views.BlogIndexView.as_view(), name="blog"),
    path("blog/<slug:slug>/", views.BlogPostView.as_view(), name="blog_post"),
    path("terms/", views.TermsView.as_view(), name="terms"),
    path("privacy/", views.PrivacyView.as_view(), name="privacy"),
    path("faq/", views.FAQView.as_view(), name="faq"),
    path("offers/", views.OffersView.as_view(), name="offers"),
    path("reviews/", views.ReviewsView.as_view(), name="reviews"),
    path("newsletter/", views.NewsletterSubscribeView.as_view(), name="newsletter"),
    path(
        "gallery/",
        views.GalleryView.as_view(),
        name="gallery",
    ),
    path(
        "book-table/",
        RedirectView.as_view(pattern_name="bookings:book", permanent=False),
        name="book_table",
    ),
    path(
        "contact-us/",
        RedirectView.as_view(pattern_name="contact:contact", permanent=False),
        name="contact",
    ),
]
