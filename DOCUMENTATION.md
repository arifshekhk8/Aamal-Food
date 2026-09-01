# Aamal Food — Project Documentation

This is a plain-English guide to how the project works, written for the team
(Group 6 — Straw Hat). For every feature it explains what it does, how a user
triggers it, and **exactly which file and function** to open if you want to
read or change the code.

If you're new to Django: a request comes in through a **URL** (`urls.py`),
gets handled by a **view** (`views.py` — the actual logic), the view reads/
writes the database through a **model** (`models.py`), and finally renders a
**template** (an `.html` file) to send back to the browser.

---

## 1. Tech stack

| Layer | Tool |
|---|---|
| Backend framework | Django 5.2 (Python) |
| Database | SQLite (`db.sqlite3`) |
| Frontend | Django templates + Bootstrap 5 + custom CSS |
| Payments | Stripe (card, international) + SSLCommerz (card/bKash/Nagad, Bangladesh) |
| Admin panel | Custom-built (`admin_panel` app) — **not** Django's built-in admin |

---

## 2. Project structure

```
Aamal-Food/
├── ec/                     # Django project settings (the whole site's config)
│   ├── settings.py         # Database, installed apps, session config, payment keys
│   ├── urls.py             # Top-level URL routing
│   └── session_middleware.py  # Gives customers and admins separate login cookies
├── app1/                   # The customer-facing storefront app
│   ├── models.py           # Product, Customer, Cart, Order, Payment, Wishlist...
│   ├── views.py            # All storefront logic (browsing, cart, checkout...)
│   ├── urls.py              # Storefront URL routes
│   ├── forms.py             # Registration/login/profile forms
│   ├── stripe_utils.py      # Stripe-specific helper functions
│   ├── api_views.py         # JSON API endpoints used by some pages
│   ├── context_processors.py # Makes category list available on every page
│   ├── static/app/          # CSS, JS, images for the storefront
│   └── templates/app/       # HTML pages for the storefront
├── admin_panel/             # The staff/admin dashboard app
│   ├── models.py            # Staff, Inventory, DeliveryAssignment, PaymentVerification...
│   ├── views.py              # All admin logic (dashboard, inventory, orders, payments...)
│   ├── urls.py                # Admin URL routes (all start with /admin_panel/)
│   ├── auth.py                 # Custom login rule: only staff/superusers can log in here
│   ├── decorators.py            # @admin_required — blocks non-staff from admin pages
│   ├── static/admin_panel/       # Admin panel's own CSS
│   └── templates/admin_panel/     # HTML pages for the admin panel
├── requirements.txt          # Python packages needed to run the project
└── .env                      # Payment gateway secret keys (NOT committed to git)
```

---

## 3. How to run it locally

```bash
cd Aamal-Food
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then visit `http://127.0.0.1:8000/` for the storefront, or
`http://127.0.0.1:8000/admin_panel/login/` for the admin panel (you need a
user with `is_staff=True` — create one with `python manage.py createsuperuser`).

Payment gateway testing needs a `.env` file in the project root with:

```
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
SSLCZ_STORE_ID=...
SSLCZ_STORE_PASS=...
```

Ask whoever set up the gateway accounts for these — never commit this file.

---

## 4. Customer-facing features

### 4.1 Product Catalog & Category Browsing
Browsing the home page, a category page, or a single product.

- **Model:** `Product` — `app1/models.py:24`
- **Views:**
  - Home page → `home()` — `app1/views.py:173`
  - Category page (e.g. "Breads & Buns") → `CategoryView` — `app1/views.py:202`
  - Category page by product title match → `CategoryTitle` — `app1/views.py:214`
  - Single product page → `ProductDetail` — `app1/views.py:231`
- **Templates:** `app1/templates/app/home.html`, `category.html`, `productdetail.html`
- **URLs:** `home`, `category`, `category-title`, `product-detail` — `app1/urls.py:11-18`
- **How the header dropdown works:** the "Products" menu is built dynamically
  from whichever categories actually have products in stock, so it never
  links to an empty category. That list is injected into every page by
  `nav_categories()` in `app1/context_processors.py`.

### 4.2 User Registration, Login & Profile
- **Model:** `Customer` (one per address; a `User` can have several) — `app1/models.py:34`
- **Views:**
  - Sign up → `CustomerRegistrationView` — `app1/views.py:242`
  - Login → Django's built-in `LoginView`, wired in `app1/urls.py:43`
  - Profile edit → `ProfileView` — `app1/views.py:262`
  - Manage addresses → `address()` / `updateAddress` — `app1/views.py:289,299`
- **Templates:** `login.html`, `customerregistration.html`, `profile.html`, `address.html`, `updateAddress.html`

### 4.3 Password Reset & Account Security
Standard Django auth views with custom templates/forms so they match the site's look.

- **Forms:** `MyPasswordResetForm`, `MySetPasswordForm`, `MyPasswordChangeForm` — `app1/forms.py`
- **URLs:** `password_reset`, `password_reset_confirm`, `passwordchange`, etc. — `app1/urls.py:50-63`
- **Templates:** `password_reset*.html`, `changepassword.html`

### 4.4 Shopping Cart
- **Model:** `Cart` (one row per user+product+quantity) — `app1/models.py:48`
- **Views:** `add_to_cart()`, `show_cart()`, `plus_cart()`, `minus_cart()`, `remove_cart()` — `app1/views.py:327-576`
- **Template:** `addtocart.html`
- **How it updates instantly:** the +/- buttons call `plus_cart`/`minus_cart`
  over AJAX (see `app1/static/app/js/myscript.js`) and just update the
  quantity/total on the page without a full reload.

### 4.5 Wishlist
- **Model:** `Wishlist` — `app1/models.py:201`
- **Views:** `show_wishlist()`, `plus_wishlist()`, `minus_wishlist()` — `app1/views.py:578-617`
- **Template:** `wishlist.html`

### 4.6 Search
- **View:** `search()` — `app1/views.py:619` (matches products by title)
- **URL:** `search` — `app1/urls.py:37`
- **Template:** `search.html`

### 4.7 Checkout & Dual Payment Gateway (the most complex feature)
This is the order-placement flow. It supports **Cash on Delivery**, **Stripe**
(international cards, test mode), and **SSLCommerz** (Bangladesh: card,
bKash, Nagad — sandbox).

- **View:** `checkout` class — `app1/views.py:357`
  - `GET` (`checkout.get`) shows the order summary + address + payment method form.
  - `POST` (`checkout.post`) does the real work, starting at `app1/views.py:417`:
    - Creates the `Order` and `OrderItem` rows first, before touching any gateway.
    - `payment_method == 'cash_on_delivery'` (line 417) → confirms the order immediately.
    - `payment_method == 'stripe'` (line 431) → calls `create_checkout_session()`
      in `app1/stripe_utils.py:40`, which builds a Stripe Checkout Session and
      redirects the customer to Stripe's own hosted payment page.
    - `payment_method == 'sslcommerz'` (line 450) → calls the `sslcommerz-lib`
      package directly to create a session and redirects to SSLCommerz's
      sandbox payment page.
  - The cart is **not** cleared until payment is actually confirmed — if the
    customer cancels on the gateway's page, their cart is still there to retry.
- **Gateway callbacks** (the gateway redirects the browser back here after
  payment) — all in `app1/views.py`:
  - `payment_success()` — line 40. Handles both Stripe (reads `session_id`)
    and SSLCommerz (reads `val_id`/`tran_id`) callbacks, verifies the payment
    with the gateway's API, and marks the `Order`/`Payment` as confirmed/verified.
  - `payment_fail()` — line 126, `payment_cancel()` — line 137.
  - A small helper `_param()` at line 32 reads a value from either `POST` or
    `GET`, because Stripe redirects via GET but SSLCommerz redirects via POST.
- **Template:** `checkout.html`
- **Models involved:** `Order` (`app1/models.py:168`), `OrderItem` (`:188`), `Payment` (`:82`)
- **Keys:** read from `.env` via `ec/settings.py` (`STRIPE_*`, `SSLCZ_*` settings)

### 4.8 Order Placement & Tracking
- **View:** `orders()` — `app1/views.py:496` — lists all of a customer's past orders with live status.
- **Template:** `orders.html` — shows a progress bar (Pending → Confirmed →
  Preparing → Out for Delivery → Delivered) driven by `Order.status`.
- **Model:** `Order.ORDER_STATUS_CHOICES` — `app1/models.py:159`

---

## 5. Admin panel features

Everything below lives under `/admin_panel/` and requires a staff or
superuser account. Access control is enforced by the `@admin_required`
decorator (`admin_panel/decorators.py`), applied to every admin view.

### 5.1 Login / Logout
- **Login:** `AdminLoginView` — `admin_panel/views.py:31` (custom `AdminAuthBackend`
  in `admin_panel/auth.py` rejects any account that isn't staff/superuser).
- **Session isolation:** customers and admins get different cookies
  (`user_sessionid` vs `admin_sessionid`) so logging into one doesn't affect
  the other — see `ec/session_middleware.py`.

### 5.2 Dashboard
- **View:** `dashboard()` — `admin_panel/views.py:47`
- **Template:** `admin_panel/templates/admin_panel/dashboard.html`
- Shows total products/customers/orders, pending orders, a 7-day sales chart,
  top-selling products, low-stock items, and recent orders.

### 5.3 Inventory Management
- **Model:** `Inventory` (stock level per product) + `InventoryLog` (history of changes) — `admin_panel/models.py:48,64`
- **Views:** `inventory_list`, `add_inventory`, `update_inventory`,
  `delete_inventory`, `inventory_update_stock`, `inventory_logs` — `admin_panel/views.py:94-282`

### 5.4 Order Management
- **Views** (`admin_panel/views.py`):
  - List/detail → `order_list` (662), `order_detail` (772)
  - Change status (Pending/Confirmed/Preparing/Out for Delivery/Delivered/Canceled)
    → `update_order_status` (811)
  - Change payment status → `order_update_payment` (844)
  - Verify a payment with notes + receipt upload → `order_verify_payment` (878)
  - Assign a delivery staff member → `order_assign_staff` (935), or bulk-assign
    from a dedicated screen → `assign_delivery` (964)
  - Generate a printable invoice → `order_invoice` (837)
- **Templates:** `admin_panel/templates/admin_panel/orders/*.html`

### 5.5 Payment Management
- **Views:** `payment_list` (1299), `payment_detail` (1251), `verify_payment`
  (1375), `process_refund` (1449), `generate_receipt` (1428), `payment_analytics`
  (1033 — charts of payment volume/method breakdown over time)
- **Models:** `Payment` (customer-side, `app1/models.py:82`),
  `PaymentVerification` and `PaymentHistory` (admin-side audit trail,
  `admin_panel/models.py:94,114`), `Refund` (`:136`)

> **Note on status vocabulary:** `Order.payment_status` only has three valid
> values — `pending` / `verified` / `failed`. `PaymentHistory.status` is a
> separate, human-readable log with its own values (`pending`/`paid`/`failed`/
> `refunded`). The admin views translate between the two explicitly — don't
> assume they use the same words for the same thing.

### 5.6 Staff Management
- **Model:** `Staff` (linked 1-to-1 with a `User` account) — `admin_panel/models.py:13`
- **Views:** `staff_list`, `add_staff`, `update_staff`, `delete_staff`,
  `salary_payment`, `salary_management` — `admin_panel/views.py:283-527`

### 5.7 Customer Management
- **Views:** `customer_list`, `customer_detail`, `customer_edit`,
  `customer_create`, `customer_activate`/`deactivate` — `admin_panel/views.py:528-661`

### 5.8 Reports
- **Views:** `sales_report` (1644), `inventory_report` (1687) — aggregate
  numbers pulled straight from `Order`/`OrderItem`/`Inventory`.
- **CSV export:** every list page (`inventory`, `staff`, `customers`,
  `orders`, `payments`) has an Export button → `export_report()` — `admin_panel/views.py:1786`

---

## 6. Data model quick reference

| Model | File | What it represents |
|---|---|---|
| `Product` | `app1/models.py` | An item for sale (bread, cake, etc.) |
| `Customer` | `app1/models.py` | One shipping address for a `User` (a user can have several) |
| `Cart` | `app1/models.py` | An item currently in someone's cart |
| `Wishlist` | `app1/models.py` | An item someone saved for later |
| `Order` | `app1/models.py` | A placed order — has `status` (fulfillment) and `payment_status` (payment) |
| `OrderItem` | `app1/models.py` | One product line within an `Order` |
| `Payment` | `app1/models.py` | A payment attempt against an `Order` (Stripe/SSLCommerz/COD) |
| `Staff` | `admin_panel/models.py` | An employee account (kitchen, delivery, support...) |
| `Inventory` / `InventoryLog` | `admin_panel/models.py` | Stock level per product + history of changes |
| `DeliveryAssignment` | `admin_panel/models.py` | Which staff member is delivering which order |
| `PaymentVerification` | `admin_panel/models.py` | Admin's manual review of a payment |
| `PaymentHistory` | `admin_panel/models.py` | Audit log of payment-status changes |

---

## 7. Known limitations

- Payment gateways run in **sandbox/test mode** — no real money moves.
  Stripe's test card is `4242 4242 4242 4242`; SSLCommerz's sandbox page
  offers its own test card/bKash/Nagad options.
- The `Staff.phone`/`Staff.contact` fields are duplicates of each other
  (legacy from an earlier version of the model) — either can be used.
- `db.sqlite3` in the repo is a fresh demo database (product catalog + one
  demo admin + one demo customer — see the README's Demo Accounts section).
  There's no order/inventory/staff history yet; that builds up as the team
  uses the site.
