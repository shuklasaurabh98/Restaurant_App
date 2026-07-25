from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.OwnerDashboardView.as_view(), name="owner"),
    path("inventory/", views.InventoryBoardView.as_view(), name="inventory"),
    path("inventory/<int:pk>/toggle/", views.InventoryToggleView.as_view(), name="inventory_toggle"),
    path("tables/", views.QRTablesView.as_view(), name="qr_tables"),
]
