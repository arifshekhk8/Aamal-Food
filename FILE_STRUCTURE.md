# Amal Foods Project File Structure

## Overview

This document provides a visual representation of the project's file structure to help you understand where different components are located and how they relate to each other.

## Main Project Structure

```
amal_foods_03/
├── app1/                  # Main customer-facing application
├── admin_panel/           # Admin dashboard application
├── ec/                    # Project configuration
├── media/                 # User-uploaded files
├── static/                # Static files (CSS, JS, images)
├── templates/             # Project-wide templates
├── manage.py              # Django management script
├── requirements.txt       # Project dependencies
├── README.md              # Project documentation
├── DASHBOARD_CHARTS.md    # Dashboard charts documentation
└── FILE_STRUCTURE.md      # This file
```

## Customer Application (app1)

```
app1/
├── migrations/            # Database migrations
├── static/                # Static files for customer app
│   └── app/
│       ├── css/           # CSS stylesheets
│       ├── js/            # JavaScript files
│       └── images/        # Image assets
├── templates/             # HTML templates
│   └── app/
│       ├── base.html      # Base template for customer pages
│       ├── index.html     # Homepage template
│       ├── product_list.html  # Product listing template
│       ├── product_detail.html  # Product detail template
│       ├── cart.html      # Shopping cart template
│       ├── checkout.html  # Checkout template
│       └── ...            # Other templates
├── __init__.py           # Python package indicator
├── admin.py              # Django admin configuration
├── apps.py               # App configuration
├── models.py             # Database models
├── views.py              # View functions
├── api_views.py          # API endpoints
├── stripe_utils.py       # Stripe payment utilities
├── forms.py              # Form definitions
├── urls.py               # URL routing
└── tests.py              # Unit tests
```

## Admin Dashboard (admin_panel)

```
admin_panel/
├── migrations/            # Database migrations
├── static/                # Static files for admin panel
│   └── admin_panel/
│       ├── css/           # CSS stylesheets
│       ├── js/            # JavaScript files
│       └── images/        # Image assets
├── templates/             # HTML templates
│   └── admin_panel/
│       ├── base.html      # Base template with sidebar
│       ├── dashboard.html # Main dashboard template
│       ├── orders/        # Order management templates
│       │   ├── order_list.html
│       │   └── order_detail.html
│       ├── payments/      # Payment management templates
│       │   ├── payment_list.html
│       │   └── payment_detail.html
│       ├── inventory/     # Inventory management templates
│       │   ├── product_list.html
│       │   └── product_detail.html
│       └── ...            # Other templates
├── __init__.py           # Python package indicator
├── admin.py              # Django admin configuration
├── apps.py               # App configuration
├── models.py             # Database models
├── views.py              # View functions
├── forms.py              # Form definitions
├── urls.py               # URL routing
└── tests.py              # Unit tests
```

## Project Configuration (ec)

```
ec/
├── __init__.py           # Python package indicator
├── settings.py           # Django settings
├── urls.py               # Main URL configuration
├── asgi.py               # ASGI configuration
└── wsgi.py               # WSGI configuration
```

## Key Files Explained

### Customer Application (app1)

- **models.py**: Contains database models for products, orders, payments, etc.
  - `Product`: Product information (title, description, price, etc.)
  - `Customer`: Customer profile information
  - `Order`: Order information (customer, shipping details, status)
  - `OrderItem`: Individual items within an order
  - `Payment`: Payment information (amount, method, status)

- **views.py**: Contains view functions for customer-facing pages
  - `home`: Homepage view
  - `product_list`: Product listing view
  - `product_detail`: Product detail view
  - `cart`: Shopping cart view
  - `checkout`: Checkout view
  - `payment`: Payment processing view

- **api_views.py**: API endpoints for AJAX functionality
  - `add_to_cart`: Add product to cart
  - `update_cart`: Update cart quantities
  - `remove_from_cart`: Remove product from cart
  - `process_payment`: Process payment via Stripe

### Admin Dashboard (admin_panel)

- **models.py**: Contains admin-specific models
  - `Staff`: Staff member information
  - `Inventory`: Product inventory tracking
  - `PaymentVerification`: Payment verification records

- **views.py**: Contains view functions for admin dashboard
  - `dashboard`: Main dashboard view with charts
  - `order_list`: Order listing view
  - `order_detail`: Order detail view
  - `payment_list`: Payment listing view
  - `payment_detail`: Payment detail view
  - `product_list`: Product listing view
  - `product_detail`: Product detail view

## Database Relationships

```
User <-- Customer
       |
       v
Order <-- OrderItem <-- Product
  |
  v
Payment
  |
  v
PaymentVerification
```

- A User can have one Customer profile
- A Customer can have multiple Orders
- An Order can have multiple OrderItems
- Each OrderItem is linked to a Product
- An Order can have one Payment
- A Payment can have one PaymentVerification

## URL Structure

### Customer URLs

- `/` - Homepage
- `/category/<category_name>/` - Product listing by category
- `/product/<product_id>/` - Product detail
- `/cart/` - Shopping cart
- `/checkout/` - Checkout process
- `/payment/` - Payment processing
- `/account/` - User account
- `/orders/` - Order history

### Admin URLs

- `/admin_panel/` - Admin dashboard
- `/admin_panel/orders/` - Order management
- `/admin_panel/payments/` - Payment management
- `/admin_panel/inventory/` - Inventory management
- `/admin_panel/customers/` - Customer management
- `/admin_panel/staff/` - Staff management

## Static Files Organization

```
static/
├── css/                  # Global CSS files
├── js/                   # Global JavaScript files
├── images/               # Global image assets
├── fonts/                # Font files
└── vendor/               # Third-party libraries
    ├── bootstrap/        # Bootstrap framework
    ├── jquery/           # jQuery library
    ├── chart.js/         # Chart.js library
    └── ...               # Other libraries
```

## Media Files Organization

```
media/
├── products/             # Product images
├── user_uploads/         # User-uploaded files
└── temp/                 # Temporary files
```

## Development Workflow

1. Make changes to models in `app1/models.py` or `admin_panel/models.py`
2. Create migrations: `python manage.py makemigrations`
3. Apply migrations: `python manage.py migrate`
4. Update views in `app1/views.py` or `admin_panel/views.py`
5. Update templates in `app1/templates/` or `admin_panel/templates/`
6. Update static files in `app1/static/` or `admin_panel/static/`
7. Run the development server: `python manage.py runserver`
8. Test changes at http://localhost:8000/