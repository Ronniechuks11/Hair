# Hairah Cake & More — Flask Storefront Demonstration

A modular Flask e-commerce demonstration for **Hairah Cake & More**, built with Python, Flask, SQLAlchemy, SQLite, Jinja2, HTML, CSS and vanilla JavaScript. The project includes a responsive branded storefront, catalogue, cart, customer accounts, order requests, custom-order applications, notifications, transaction records and a role-protected admin studio.

> **Important — demonstration, not a live shop:** the catalogue prices are suggested NGN estimates created only to demonstrate the storefront. They are not Hairah's confirmed prices. The photos are the images supplied for this demo; some images represent inspiration for categories such as gifts and small chops, not verified inventory. Contact information, delivery terms, pickup details, policies and payment credentials are placeholders. Confirm all of these with the business before making the site public.

## 1. Included modules

1. **Landing page:** brand navigation, product/category highlights, gallery, about preview, custom-order call to action and newsletter signup.
2. **Authentication:** customer registration, login, logout, password hashing, role checks and a development-only reset-link flow.
3. **Customer account:** profile, addresses, wishlist, order history, order details and transaction access.
4. **Notifications:** database-backed order/application/payment updates, unread counts, mark read/read all and delete.
5. **Applications Chart Table:** custom-order request intake, searchable/status-filtered admin list, review notes, approve/reject and conversion for registered customers.
6. **Admin studio:** database-backed overview, chart, products, orders, customers, applications, transaction reconciliation records, reviews and configurable business settings.
7. **Transactions:** customer list/detail/printable receipt and admin record reconciliation. A pending record is created with checkout; this demo does not collect money.

Additional features include catalogue search/category/sort/pagination, product-specific personalisation fields for cakes, guest and account carts, custom reference image upload, newsletter/contact enquiry storage, SEO metadata, sitemap and robots.txt, mobile layouts and reduced-motion handling.

## 2. Technology

- Python 3.10+
- Flask 3.x
- Flask-SQLAlchemy / SQLAlchemy
- Flask-Login
- Flask-WTF (CSRF protection)
- Flask-Migrate
- SQLite for local development
- Jinja2 templates, custom CSS and vanilla JavaScript
- Chart.js from CDN for the admin dashboard chart (the rest of the site does not depend on it)

## 3. Install and run

Open a terminal inside the extracted project folder.

### Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

### macOS / Linux / Termux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

Open `http://127.0.0.1:5000` in a browser. On first run, the SQLite tables and six demo categories / sample catalogue products are created automatically. The default database is stored in `instance/hairah_demo.db`.

For a development password-reset link to appear on the forgot-password screen, set `FLASK_DEBUG=1` in your environment before starting the server. Do not enable debug mode on a public deployment.

## 4. Create the first administrator

There is no default admin email or password in the project. With the virtual environment activated, run:

```bash
python create_admin.py
```

Enter the administrator's name, email and a new password (at least 12 characters). Password input is hidden in the terminal. If the email already exists, the script promotes that account and resets its password. Protect access to this script and terminal.

Then sign in at `/login`. Admin accounts are redirected to `/admin/`.

## 5. Demo catalogue and price assumptions

The seed catalogue currently uses the following **unverified demonstration estimates**:

| Demonstration item | Suggested demo amount |
|---|---:|
| Chocolate Cake Slice | ₦3,500 |
| Thoughtful Gift Box | ₦22,000 |
| Birthday Surprise Package | ₦25,000 |
| Blue Ribbon Birthday Cake | ₦26,000 |
| Elegant Pink Celebration Cake | ₦28,000 |
| Strawberry Cream Celebration Cake | ₦30,000 |
| Chocolate Drip Celebration Cake | ₦32,000 |
| Gold Butterfly Cake | ₦35,000 |
| Small Chops Party Selection | ₦18,000 |
| Custom Celebration Gift | ₦15,000 |
| Money Bouquet Arrangement | ₦45,000 |

These values are illustrative only. The money bouquet estimate is for the arrangement concept; cash value is additional and must be agreed separately. Product designs, serving sizes, flavours, materials, quantity and availability affect final quotes. Edit products through the admin studio or update `seed_demo_catalogue()` in `app/__init__.py` before reseeding a fresh database.

## 6. Business configuration before launch

1. Copy `.env.example` to `.env` and use a long, unique random `SECRET_KEY`.
2. Replace `BUSINESS_EMAIL`, `BUSINESS_PHONE`, `WHATSAPP_NUMBER` and `BUSINESS_ADDRESS` with verified details.
3. Sign in as administrator and update the editable fields under **Studio → Store settings**.
4. Replace demo images with approved, owned business photographs and update image alt text.
5. Confirm actual product names, prices, sizes, flavours, ingredients/allergens, stock rules and customisation options.
6. Set actual delivery zones, fees, lead times, cutoff rules and pickup instructions. The demo checkout currently uses a zero delivery-fee placeholder and explicitly tells customers that delivery is to be confirmed.
7. Finalise privacy, terms, cancellation and refund policies. The current footer links are placeholders, not legal policies.
8. Connect a business email provider for enquiry, newsletter and password-reset delivery. At present those events are stored in SQLite and no email is sent.

## 7. Payments and transactions

Checkout creates an order and a **pending / test transaction record**. It does not initiate a charge, accept card details, verify a gateway payment or issue refunds. The Paystack choice is only a labelled integration placeholder. Do not present these records as proof of payment.

To add live Paystack, implement the provider's current official initialize/verify/webhook flow server-side, store credentials in environment variables, verify webhook signatures, make event handling idempotent, and only mark transactions successful after provider-side verification. Never put secret credentials in JavaScript or source control. Use sandbox credentials and test thoroughly before enabling live payments.

## 8. Tests

Run:

```bash
pytest -q
```

The included tests cover core public routes, registration/login, cart and checkout record creation, customer/admin access separation and custom request intake. Tests use an in-memory SQLite database and disable CSRF only in the test configuration.

## 9. Deployment and security checklist

This package is a local development demonstration, not a production-hardened launch. Before publishing:

- Set a strong secret key and use HTTPS.
- Set `SESSION_COOKIE_SECURE=True` and `REMEMBER_COOKIE_SECURE=True` behind HTTPS.
- Disable Flask debug mode.
- Use a production WSGI server and managed database/backups.
- Review rate limiting, upload content validation, logging, email delivery and privacy retention.
- Add server-side payment gateway verification and reconciliation.
- Add finalized policy pages and confirm local consumer/legal obligations.
- Audit every admin permission and deployment secret.

All user-submitted output is rendered with Jinja autoescaping. Passwords are hashed with Werkzeug. Private order and transaction views are scoped to the signed-in customer. Admin routes require an admin role; a customer cannot change their own role through the account form.

## Vercel deployment

See [VERCEL_DEPLOYMENT.md](VERCEL_DEPLOYMENT.md) for the Vercel project settings and required environment variables. The deployment preview can use an ephemeral `/tmp` SQLite database, but a live shop must use managed PostgreSQL and persistent object storage for uploaded images.

## 10. Project map

```text
hairah_cake_and_more/
├── run.py
├── config.py
├── create_admin.py
├── requirements.txt
├── .env.example
├── README.md
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── helpers.py
│   ├── models.py
│   ├── blueprints/
│   │   ├── main/
│   │   ├── auth/
│   │   ├── shop/
│   │   ├── account/
│   │   ├── notifications/
│   │   ├── applications/
│   │   ├── transactions/
│   │   └── admin/
│   ├── templates/
│   └── static/
│       ├── css/site.css
│       ├── js/site.js
│       ├── images/
│       └── uploads/
├── instance/
└── tests/
```

## 11. Known scope boundaries

- No live payment collection, gateway verification, automated refunds or card storage.
- No outbound email, WhatsApp messaging or newsletter campaign engine; enquiries and subscriber addresses are saved locally.
- Delivery and pickup terms/fees are configurable placeholders, not real fulfilment logic.
- Demo products are seeded with estimated prices. Confirm real pricing and actual product imagery.
- Product variations, inventory reservation, coupons, full campaign/promotional publishing, image gallery CRUD and production review submission are not fully implemented in this demonstration.
- SQLite and the development server are intended for local demonstration, not high-volume production.

The project is structured so these integrations can be added without replacing the Flask application.
