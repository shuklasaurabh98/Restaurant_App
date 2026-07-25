"""Background tasks — emails, WhatsApp hooks, push fan-out."""

from __future__ import annotations

import logging

from django.conf import settings

logger = logging.getLogger(__name__)

try:
    from config.celery import app as celery_app
except Exception:  # pragma: no cover
    celery_app = None


def _task(name):
    def decorator(fn):
        if celery_app is not None:
            return celery_app.task(name=name)(fn)
        fn.delay = lambda *a, **k: fn(*a, **k)  # type: ignore[attr-defined]
        return fn

    return decorator


@_task("orders.notify_status")
def notify_order_status(order_id: int, status: str) -> None:
    """Log WhatsApp deep-link for ops / future Twilio/WhatsApp Business send."""
    from apps.orders.models import Order

    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return
    wa = getattr(settings, "SITE_WHATSAPP", "")
    if wa:
        logger.info(
            "WhatsApp alert ready: https://wa.me/%s?text=Order%%20%s%%20is%%20%s",
            wa,
            order.order_number,
            status,
        )


@_task("orders.send_receipt_email")
def send_receipt_email(order_id: int) -> None:
    from django.core.mail import send_mail
    from apps.orders.models import Order

    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return
    if not order.customer_email:
        return
    send_mail(
        subject=f"Receipt {order.order_number}",
        message=(
            f"Thanks for ordering from {getattr(settings, 'SITE_NAME', 'us')}. "
            f"Total ₹{order.total}. Track: /orders/track/{order.order_number}/"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[order.customer_email],
        fail_silently=True,
    )
