from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("menu/", views.api_menu, name="menu"),
    path("reviews/", views.api_reviews, name="reviews"),
]

