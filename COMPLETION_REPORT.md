# Hairah Cake & More — Demonstration Build Report

## Implemented in this package

- Flask application factory with separate blueprints for public pages, authentication, shop, account, notifications, custom applications, transactions and admin.
- SQLite / SQLAlchemy models for users, categories, products, product photos and variations, carts, orders and line items, custom-order applications, transactions, notifications, addresses, reviews, coupons, wishlist items, newsletter/contact messages, settings and admin activity records.
- Six seeded product categories and eleven example catalogue entries, with the supplied cake photographs copied into the project.
- Premium responsive storefront, category/catalogue pages, search, category/price/sort filtering, product details and cake-specific preference fields.
- Guest cart and logged-in cart; guest cart merges into the customer cart after sign-in.
- Customer registration with terms acknowledgement, login, logout, profile, saved addresses, wishlist, order history and private transaction details.
- Custom-order application submission with optional reference image and database record; admin review, approve/reject, internal note and registered-customer conversion.
- In-app notifications for order, application and transaction updates.
- Admin dashboard with database metrics and charts, product CRUD/archive, order status updates, customer lookup, applications, transaction record review, reviews and editable business settings.
- Transaction search/filtering and printable receipt view.
- CSRF protection, hashed passwords, admin role gate, per-customer record scoping, upload extension checks, upload size limit, error pages and Jinja autoescaping.
- Search metadata, Open Graph metadata, organization name, sitemap and robots.txt; editable policy placeholder pages.
- Local setup guide, secure interactive first-admin creation script and test suite.

## Commercial integrations and owner details still required

- Confirmed Hairah pricing, cake sizes, flavours, ingredients/allergens, product availability and approved product photography.
- Official phone, WhatsApp, email, address, social accounts, delivery/pickup zones and fees.
- Final privacy notice, terms, cancellation/refund policy and any other required legal wording.
- Outbound email/newsletter provider and password-reset delivery.
- Live Paystack integration, credentials, server-side verification and signed webhook handling. The checkout in this package only creates pending/demo records and does not charge customers.
- More complete category/variation management, inventory reservation, coupon application, promotion publishing, customer review submission and full admin gallery management.
- Production rate limiting, deployment, backups, monitoring and a full security review.

## Verification performed in the build environment

- `python -m compileall -q .` — passed.
- Jinja syntax parse across all 33 HTML templates — passed.
- Template `url_for()` endpoint reference scan — no missing endpoints found.
- Static image reference scan — no missing local image files found.
- Form scan — all detected POST forms include CSRF token fields.
- `node --check app/static/js/site.js` — passed where Node was available.
- `pytest -q` — **not run successfully**: the environment does not have Flask or Flask extensions installed, and pip could not reach PyPI because network name resolution was unavailable. Tests are included and must be run after installing `requirements.txt` in a normal Python environment.
- Browser screenshot capture was unavailable because Chromium navigation was blocked by the sandbox policy. No screenshots are represented as completed.

This is a connected local demonstration build, not a production payment-enabled storefront. The README explains the remaining launch work.
