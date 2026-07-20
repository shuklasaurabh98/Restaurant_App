"""
Settings package.

Default to development when DJANGO_SETTINGS_MODULE is set to ``config.settings``.
Prefer explicit modules: ``config.settings.development`` or ``config.settings.production``.
"""

from .development import *  # noqa: F401, F403
