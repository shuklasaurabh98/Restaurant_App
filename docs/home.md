# Home module

## Purpose

Public marketing site shell: home page, about, legal pages, and “coming soon” placeholders for future modules.

## Structure

```
apps/home/
  views.py
  urls.py
  context_processors.py   SITE_* branding
  forms.py / services.py / serializers.py / utils.py  (placeholders)
  tests.py
```

## URLs

| Path | Name |
|------|------|
| `/` | `home:index` |
| `/about/` | `home:about` |
| `/menu/` | `home:menu` (placeholder) |
| `/offers/` | `home:offers` |
| `/gallery/` | `home:gallery` |
| `/book-table/` | `home:book_table` |
| `/order/` | `home:order` |
| `/track-order/` | `home:track_order` |
| `/contact/` | `home:contact` |
| `/terms/` | `home:terms` |
| `/privacy/` | `home:privacy` |
| `/faq/` | `home:faq` |

## Templates

- `templates/home/index.html` — full Phase 1 home composition
- `templates/partials/navbar.html`, `footer.html`
- `templates/base.html`

## Tests

```bash
python manage.py test apps.home
```
