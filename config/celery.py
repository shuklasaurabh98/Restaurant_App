"""
Celery application stub for later phases.

Import this module when Redis/Celery workers are introduced.
"""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

try:
    from celery import Celery
except ImportError:  # Celery not installed in Phase 1
    Celery = None  # type: ignore[misc, assignment]

if Celery is not None:
    app = Celery("restaurant_management")
    app.config_from_object("django.conf:settings", namespace="CELERY")
    app.autodiscover_tasks()
else:
    app = None
