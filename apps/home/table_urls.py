from django.urls import path

from .views import TableQROrderView

urlpatterns = [
    path("", TableQROrderView.as_view(), name="table_order"),
]
