from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("menu/", views.api_menu, name="menu"),
    path("reviews/", views.api_reviews, name="reviews"),
    path("branches/", views.api_branches, name="branches"),
    path("orders/mine/", views.api_orders_mine, name="orders_mine"),
]
