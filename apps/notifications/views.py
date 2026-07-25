"""Notification views."""

import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView

from .models import Notification, PushSubscription
from .services import NotificationService


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = "notifications/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 20

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class MarkNotificationReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        note = get_object_or_404(Notification, pk=pk, user=request.user)
        note.mark_read()
        if note.link:
            return redirect(note.link)
        return redirect("notifications:list")


class MarkAllReadView(LoginRequiredMixin, View):
    def post(self, request):
        NotificationService.mark_all_read(request.user)
        return redirect("notifications:list")


class PushSubscribeView(View):
    """Store browser push subscription (Web Push ready)."""

    def post(self, request):
        try:
            payload = json.loads(request.body.decode() or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"ok": False}, status=400)
        endpoint = payload.get("endpoint")
        keys = payload.get("keys") or {}
        if not endpoint or not keys.get("p256dh") or not keys.get("auth"):
            return JsonResponse({"ok": False, "detail": "Invalid subscription"}, status=400)
        user = request.user if request.user.is_authenticated else None
        PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={
                "user": user,
                "p256dh": keys["p256dh"],
                "auth": keys["auth"],
                "user_agent": request.META.get("HTTP_USER_AGENT", "")[:255],
            },
        )
        return JsonResponse({"ok": True})
