"""Menu URL routes."""

from django.urls import path

from . import views

app_name = "menu"

urlpatterns = [
    path("", views.MenuListView.as_view(), name="list"),
    path("wishlist/", views.WishlistView.as_view(), name="wishlist"),
    path("assistant/", views.MenuAssistantAPIView.as_view(), name="assistant"),
    path("<slug:slug>/review/", views.AddReviewView.as_view(), name="review"),
    path("<slug:slug>/wishlist/", views.ToggleWishlistView.as_view(), name="toggle_wishlist"),
    path("<slug:slug>/", views.MenuDetailView.as_view(), name="detail"),
]
