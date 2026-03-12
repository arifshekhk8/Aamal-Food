# Amal Foods — E-Commerce Platform

A full-featured e-commerce web application for **Amal Foods**, a Bangladeshi bakery and sweets business. Built with Django 5.2, it includes a customer-facing storefront and a custom admin dashboard for business operations.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Running the Project](#running-the-project)
- [Admin Panel Access](#admin-panel-access)
- [Payment Configuration](#payment-configuration)
- [Environment Variables](#environment-variables)

---

## Features

**Customer Side:**

- Product browsing by category (Breads, Buns, Cookies, Savouries, Celebration Cakes, Dry Sweets, Sweets)
- User registration, login, and profile management
- Shopping cart and wishlist
- Checkout with Stripe and SSLCommerz payment gateways
- Order tracking and order history
- Password reset and change

**Admin Panel:**

- Dashboard with sales analytics and charts
- Inventory management with stock tracking, low-stock alerts, and expiry dates
- Order management with status updates, invoices, and delivery assignment
- Staff management with roles (admin, delivery, kitchen, support) and salary tracking
- Customer management with activate/deactivate
- Payment verification, refunds, and reminders
- CSV export for reports

---

## Tech Stack

| Component | Technology                              |
| --------- | --------------------------------------- |
| Backend   | Django 5.2                              |
| Database  | SQLite3                                 |
| Payments  | Stripe, SSLCommerz                      |
| Frontend  | Django Templates, Bootstrap, JavaScript |
| Language  | Python 3.13                             |

---

## Project Structure

```
amal_foods_03/
├── manage.py              # Django management entry point
├── ec/                    # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   ├── asgi.py
│   └── session_middleware.py
├── app1/                  # Customer-facing app
│   ├── models.py          # Product, Customer, Cart, Order, Payment, Wishlist
│   ├── views.py           # Customer views
│   ├── api_views.py       # AJAX/API endpoints
│   ├── stripe_utils.py    # Stripe payment helpers
│   ├── templates/app/     # Customer HTML templates
│   └── static/app/        # CSS, JS, images
├── admin_panel/           # Admin dashboard app
│   ├── models.py          # Staff, Inventory, DeliveryAssignment, Refund, etc.
│   ├── views.py           # Admin views (50+ endpoints)
│   ├── auth.py            # Custom admin authentication backend
│   ├── decorators.py      # @admin_required decorator
│   ├── forms.py           # Admin forms
│   └── templates/admin_panel/
├── media/                 # Uploaded files (product images, receipts, staff photos)
├── db.sqlite3             # SQLite database
└── myenv/                 # Python virtual environment
```

---

## Prerequisites

- **Python 3.10+** (developed with Python 3.13)
- **pip** (Python package manager)
- **Git** (optional, for version control)

---

## Installation & Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd amal_foods_03
```

### 2. Create a Virtual Environment

```bash
python3 -m venv myenv
```

### 3. Activate the Virtual Environment

**macOS / Linux:**

```bash
source myenv/bin/activate
```

**Windows:**

```bash
myenv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install django stripe sslcommerz-lib pillow requests
```

### 5. Apply Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a Superuser (Admin Account)

```bash
python manage.py createsuperuser
```

You will be prompted to enter:

- **Username** — choose any username (e.g., `admin`)
- **Email** — your email address
- **Password** — choose a strong password

> This superuser account is used to log into both the Django default admin and the custom Admin Panel.

### 7. (Optional) Collect Static Files

```bash
python manage.py collectstatic
```

---

## Running the Project

### Start the Development Server

```bash
python manage.py runserver
```

The server will start at: **http://127.0.0.1:8000/**

### Available URLs

| URL                                        | Description                       |
| ------------------------------------------ | --------------------------------- |
| `http://127.0.0.1:8000/`                   | Customer-facing storefront (Home) |
| `http://127.0.0.1:8000/admin_panel/login/` | Admin Panel login page            |
| `http://127.0.0.1:8000/admin/`             | Django built-in admin interface   |

---

## Admin Panel Access

The custom admin panel is separate from Django's built-in admin. It provides a full business management dashboard.

### How to Access

1. **Start the server:**

   ```bash
   python manage.py runserver
   ```

2. **Open the admin panel login page in your browser:**

   ```
   http://127.0.0.1:8000/admin_panel/login/
   ```

3. **Log in with your superuser credentials** (created during `createsuperuser` step).

### Who Can Access the Admin Panel?

Only users with **one of the following** can log in:

- `is_superuser = True` (superuser created via `createsuperuser`)
- `is_staff = True`
- A linked `Staff` profile in the admin panel

### Creating Additional Admin/Staff Users

You can create staff users from the admin panel itself:

1. Log in as superuser
2. Navigate to **Staff Management**
3. Add new staff members with roles: `admin`, `delivery`, `kitchen`, or `support`

Or via the Django shell:

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User
user = User.objects.create_user('staffuser', 'staff@example.com', 'password123')
user.is_staff = True
user.save()
```

### Admin Panel Features

Once logged in, the dashboard provides access to:

- **Dashboard** — Sales overview, analytics charts, recent orders
- **Inventory** — Add/edit products, update stock, view stock logs, export CSV
- **Orders** — View/update order status, assign delivery, generate invoices
- **Payments** — Verify payments, process refunds, send reminders, view analytics
- **Staff** — Manage employees, roles, salaries, and salary payments
- **Customers** — View customer list, activate/deactivate accounts, export CSV
- **Reports** — Sales reports and inventory reports with CSV export

---

## Payment Configuration

The project supports two payment gateways (currently configured with **test/sandbox** keys):

### Stripe (International Payments)

- Test mode is enabled by default
- Keys are read from environment variables with fallback test values

### SSLCommerz (Bangladeshi Payments)

- Sandbox mode is enabled by default
- Keys are read from environment variables with fallback sandbox values

---

## Environment Variables

For production, set these environment variables instead of using the hardcoded test keys:

```bash
# Stripe
export STRIPE_PUBLISHABLE_KEY="pk_live_..."
export STRIPE_SECRET_KEY="sk_live_..."
export STRIPE_WEBHOOK_SECRET="whsec_..."

# SSLCommerz
export SSLCZ_STORE_ID="your_store_id"
export SSLCZ_STORE_PASS="your_store_pass"
```

Or create a `.env` file in the project root (make sure it's in `.gitignore`):

```
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
SSLCZ_STORE_ID=your_store_id
SSLCZ_STORE_PASS=your_store_pass
```

> **Note:** For production, also update `SECRET_KEY`, set `DEBUG = False`, and configure `ALLOWED_HOSTS` in `ec/settings.py`.

---

## Quick Command Reference

```bash
# Activate virtual environment
source myenv/bin/activate          # macOS/Linux
myenv\Scripts\activate             # Windows

# Install dependencies
pip install django stripe sslcommerz-lib pillow requests

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (admin account)
python manage.py createsuperuser

# Start development server
python manage.py runserver

# Open in browser
# Customer site:  http://127.0.0.1:8000/
# Admin panel:    http://127.0.0.1:8000/admin_panel/login/
# Django admin:   http://127.0.0.1:8000/admin/
```

For any questions or support, please contact the development team.
