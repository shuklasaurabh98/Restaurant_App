"""Order URLs."""

from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.OnlineOrderLandingView.as_view(), name="online"),
    path("my-orders/", views.OrderListView.as_view(), name="list"),
    path(
        "my-orders/<str:order_number>/again/",
        views.OrderAgainView.as_view(),
        name="order_again",
    ),
    path("checkout/", views.CheckoutCartView.as_view(), name="checkout"),
    path("checkout/<slug:slug>/", views.CheckoutItemView.as_view(), name="checkout_item"),
    path(
        "pay/<str:order_number>/",
        views.OrderPaymentView.as_view(),
        name="payment",
    ),
    path(
        "pay/<str:order_number>/verify/",
        views.OrderPaymentVerifyView.as_view(),
        name="payment_verify",
    ),
    path(
        "confirmation/<str:order_number>/",
        views.OrderConfirmationView.as_view(),
        name="confirmation",
    ),
    path("track/<str:order_number>/", views.OrderTrackView.as_view(), name="track"),
    path(
        "track/<str:order_number>/status/",
        views.OrderTrackStatusAPIView.as_view(),
        name="track_status",
    ),
    path(
        "receipt/<str:order_number>/",
        views.OrderReceiptView.as_view(),
        name="receipt",
    ),
    path(
        "pay/<str:order_number>/refund/",
        views.OrderRefundView.as_view(),
        name="refund",
    ),
    path("webhook/razorpay/", views.RazorpayWebhookView.as_view(), name="razorpay_webhook"),
    path("track/", views.OrderListView.as_view(), name="track_list"),
]
