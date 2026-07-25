"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.home.pwa import ServiceWorkerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/", include("apps.home.api_urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("accounts/", include("allauth.urls")),
    path("menu/", include("apps.menu.urls")),
    path("cart/", include("apps.cart.urls")),
    path("orders/", include("apps.orders.urls")),
    path("staff/", include("apps.orders.staff_urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("bookings/", include("apps.bookings.urls")),
    path("contact/", include("apps.contact.urls")),
    path("t/<str:token>/", include("apps.home.table_urls")),
    path("sw.js", ServiceWorkerView.as_view(), name="service_worker"),
    path("", include("apps.home.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

admin.site.site_header = "Shukla's Family Restaurant Administration"
admin.site.site_title = "Shukla's Family Restaurant Admin"
admin.site.index_title = "Restaurant Management Dashboard"
