"""Booking URLs."""

from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.BookTableView.as_view(), name="book"),
    path("my/", views.MyBookingsView.as_view(), name="my_bookings"),
    path(
        "success/<str:booking_number>/",
        views.BookingSuccessView.as_view(),
        name="success",
    ),
    path(
        "<str:booking_number>/",
        views.BookingDetailView.as_view(),
        name="detail",
    ),
]
