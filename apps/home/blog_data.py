"""Lightweight blog content for SEO pages.

This is a minimal v1 implementation (no database) so the public site can
ship blog/SEO pages without additional migrations.
"""

from __future__ import annotations


BLOG_POSTS = [
    {
        "slug": "weekend-brunch",
        "title": "Weekend Brunch: Family Favorites",
        "excerpt": "A cozy, crowd-pleasing spread that’s ready for your Saturday & Sunday cravings.",
        "published": "2026-07-01",
        "content": (
            "Brunch is the easiest way to turn a normal weekend into a celebration.\n\n"
            "Start with our crispy starters, then move to mains like Butter Chicken, "
            "biryani, and tandoor classics. Finish strong with our signature desserts."
        ),
    },
    {
        "slug": "festival-menu",
        "title": "Festival Menu: Special Season Specials",
        "excerpt": "Festive flavours, prepared fresh — book your table and make it count.",
        "published": "2026-06-15",
        "content": (
            "Our festival menu is crafted to feel grand without losing the comfort of home recipes.\n\n"
            "From rich gravies to smoky tandoor options, every dish is designed for sharing."
        ),
    },
    {
        "slug": "order-online-tips",
        "title": "Order Online Tips (Quick & Stress-Free)",
        "excerpt": "From saved addresses to tracking — here’s how to get the smoothest experience.",
        "published": "2026-05-20",
        "content": (
            "Want fewer follow-ups and faster confirmation? Use saved addresses, "
            "pick the correct fulfilment type, and keep delivery notes short.\n\n"
            "If you pay online, you’ll get an order confirmation and live updates."
        ),
    },
]

