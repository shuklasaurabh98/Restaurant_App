"""Razorpay payment helpers for online orders."""

from __future__ import annotations

import hashlib
import hmac
import logging
from decimal import Decimal

from django.conf import settings

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    """Raised when payment creation or verification fails."""


def razorpay_configured() -> bool:
    key_id = getattr(settings, "RAZORPAY_KEY_ID", "") or ""
    key_secret = getattr(settings, "RAZORPAY_KEY_SECRET", "") or ""
    return bool(key_id.strip() and key_secret.strip())


def amount_to_paise(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1")))


def create_razorpay_order(*, receipt: str, amount: Decimal) -> dict:
    """
    Create a Razorpay order.
    Returns dict with keys: id, amount, currency, demo (bool).
    """
    paise = amount_to_paise(amount)
    if paise < 100:
        raise PaymentError("Order total must be at least ₹1.00 for online payment.")

    if not razorpay_configured():
        # Local/dev demo order id — Checkout UI offers a simulate button
        demo_id = f"order_demo_{receipt}"
        logger.warning("Razorpay keys missing — using demo payment for %s", receipt)
        return {
            "id": demo_id,
            "amount": paise,
            "currency": "INR",
            "demo": True,
        }

    try:
        import razorpay
    except ImportError as exc:
        raise PaymentError("razorpay package is not installed.") from exc

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )
    data = client.order.create(
        {
            "amount": paise,
            "currency": "INR",
            "receipt": receipt[:40],
            "payment_capture": 1,
            "notes": {"order_number": receipt},
        }
    )
    return {
        "id": data["id"],
        "amount": data["amount"],
        "currency": data.get("currency", "INR"),
        "demo": False,
    }


def verify_payment_signature(
    *,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> bool:
    if not razorpay_configured():
        # Demo mode: accept only our demo order ids with matching fake payment id
        return (
            razorpay_order_id.startswith("order_demo_")
            and razorpay_payment_id.startswith("pay_demo_")
            and razorpay_signature == "demo_signature"
        )

    try:
        import razorpay
    except ImportError:
        return False

    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )
    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "razorpay_signature": razorpay_signature,
            }
        )
        return True
    except razorpay.errors.SignatureVerificationError:
        return False
    except Exception:
        logger.exception("Razorpay signature verification failed")
        return False


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    secret = getattr(settings, "RAZORPAY_WEBHOOK_SECRET", "") or ""
    if not secret:
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
