"""Serve PWA service worker from site root scope."""

from django.http import HttpResponse
from django.views import View
from pathlib import Path

from django.conf import settings


class ServiceWorkerView(View):
    def get(self, request):
        path = Path(settings.STATICFILES_DIRS[0]) / "js" / "sw.js"
        content = path.read_text(encoding="utf-8") if path.exists() else ""
        response = HttpResponse(content, content_type="application/javascript")
        response["Service-Worker-Allowed"] = "/"
        response["Cache-Control"] = "no-cache"
        return response
