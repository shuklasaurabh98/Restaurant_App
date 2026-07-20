"""Staff kitchen dashboard URLs."""

from django.urls import path

from apps.orders import staff_views

app_name = "staff"

urlpatterns = [
    path("", staff_views.KitchenDashboardView.as_view(), name="kitchen"),
    path(
        "orders/<str:order_number>/status/",
        staff_views.StaffOrderStatusView.as_view(),
        name="order_status",
    ),
    path(
        "bookings/<str:booking_number>/status/",
        staff_views.StaffBookingStatusView.as_view(),
        name="booking_status",
    ),
]
