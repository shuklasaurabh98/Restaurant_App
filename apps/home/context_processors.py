"""Template context processors for site-wide branding."""

from django.conf import settings


def site_settings(request):
    return {
        "SITE_NAME": getattr(settings, "SITE_NAME", "Restaurant"),
        "SITE_TAGLINE": getattr(settings, "SITE_TAGLINE", ""),
        "SITE_PHONE": getattr(settings, "SITE_PHONE", ""),
        "SITE_EMAIL": getattr(settings, "SITE_EMAIL", ""),
        "SITE_ADDRESS": getattr(settings, "SITE_ADDRESS", ""),
        "SITE_HOURS": getattr(settings, "SITE_HOURS", ""),
        "SITE_INSTAGRAM": getattr(settings, "SITE_INSTAGRAM", ""),
        "SITE_FACEBOOK": getattr(settings, "SITE_FACEBOOK", ""),
        "SITE_TWITTER": getattr(settings, "SITE_TWITTER", ""),
        "SITE_WHATSAPP": getattr(settings, "SITE_WHATSAPP", ""),
        "ELEVENLABS_AGENT_ID": getattr(settings, "ELEVENLABS_AGENT_ID", ""),
    }
