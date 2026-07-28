# CV Project Bullets — Restaurant Management System

Use **Version A** when you have more space, or **Version B** for a compact fresher / Django backend + full-stack section.  
Copy only one version into your CV (do not paste both).

---

## Project header (shared)

**Restaurant Management System**  
Full-stack Django web app for online ordering, table bookings, payments & kitchen operations

**Tech stack:** Python · Django 5 · PostgreSQL · Redis · Celery · Razorpay · Bootstrap · Docker · PWA · i18n (EN/HI)

**Skills line (optional):**  
`Python · Django · ORM · Razorpay · PostgreSQL · Redis · Celery · REST APIs · HTML/CSS/JS · Bootstrap · Docker · Git`

---

## Version A — Detailed (more space)

- Built an end-to-end restaurant platform covering **menu browsing, cart/checkout, table bookings, order tracking, and staff operations** in a modular Django multi-app architecture.
- Integrated **Razorpay** for online payments (order creation, checkout verification, webhook handling) with **COD** and a local demo-pay fallback for development.
- Implemented **role-based access** (customer, kitchen, waiter, manager) with a **kitchen board** for live order status updates and booking oversight.
- Designed an **owner analytics dashboard** with revenue/orders KPIs, week-over-week trends, daily sales charts, payment & fulfillment mix, top dishes, and booking stats.
- Added **QR-based dine-in ordering** via tokenized table links that set session context and route guests into the ordering flow.
- Built **loyalty points** (earn on delivered orders, redeem at checkout) plus coupons, wishlist, reviews, and dish recommendations.
- Developed a **rule-based AI menu assistant** (diet/budget/allergen-aware suggestions) and optional **ElevenLabs voice** support for conversational customer help.
- Delivered a polished customer experience: **bilingual EN/HI UI**, offers/gallery/blog, PWA (manifest + service worker), and responsive dark-green/gold branding.
- Containerized the stack with **Docker Compose** (web, Celery worker, PostgreSQL, Redis) and production-oriented setup using **Gunicorn + WhiteNoise**.

### Version A — shorter alternate (if still too long)

- Developed a full-stack Django restaurant app with online ordering, bookings, Razorpay payments, and kitchen ops.
- Built owner analytics (revenue, trends, payment mix, top dishes) and a staff kitchen board for order status management.
- Added QR table ordering, loyalty/coupons, EN/HI i18n, PWA support, and Dockerized deployment (Postgres/Redis/Celery).

---

## Version B — Compact (fresher · Django backend / full-stack)

**Restaurant Management System** | Django · PostgreSQL · Razorpay · Docker  
*Full-stack web app for online ordering, bookings, payments & kitchen operations*

- Built a modular **Django** restaurant platform (menu, cart, orders, bookings, accounts) with **PostgreSQL**, custom user roles, and REST-style JSON APIs for tracking and menu data.
- Integrated **Razorpay** end-to-end (create order → checkout verify → webhook) with COD support and secure payment status updates on the order model.
- Developed **staff kitchen board** and **owner analytics dashboard** using Django ORM aggregates (`Sum`, `Count`, `TruncDate`) for revenue, trends, payment mix, and top dishes.
- Implemented full-stack features: session cart & checkout, QR dine-in ordering, loyalty/coupons, EN/HI **i18n**, responsive Bootstrap UI, and PWA shell.
- Containerized the app with **Docker Compose** (Gunicorn, Celery, Redis, PostgreSQL) for a production-like local/deploy setup.

---

## Optional impact lines (add only if true)

- Used by / demoed for **Shukla’s Family Restaurant** as a digital ordering + reservation system.
- Reduced manual order handling by centralizing kitchen status and owner reporting in one dashboard.
- Improved guest UX with search/filters, order tracking, and mobile-first PWA installability.

---

## Do not claim (unless you finish these flows)

- Full WhatsApp / Twilio messaging
- Real NLP / ML sentiment analysis (current logic is rating-based)
- Complete web push send pipeline (subscribe model exists; send path is partial)
- Full gift-card / wallet / referral-redeem product

---

## Quick pick guide

| Situation                         | Use        |
|-----------------------------------|------------|
| 1-page CV, fresher, backend focus | Version B  |
| More project space / portfolio CV | Version A  |
| Very tight space                  | Version A shorter alternate |

---

*Last updated: July 2026 · for personal CV use only*
