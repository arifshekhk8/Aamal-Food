# Amal Foods Quick Start Guide

## Overview

This quick start guide will help you get up and running with the Amal Foods e-commerce platform in minutes. Follow these steps to set up the development environment and start exploring the application.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git (optional, for version control)

## Setup Steps

### 1. Clone or Download the Project

If using Git:
```bash
git clone <repository-url>
cd amal_foods_03
```

Or simply extract the project files to a directory of your choice.

### 2. Create a Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run Migrations

```bash
python manage.py migrate
```

### 5. Create a Superuser (Admin Account)

```bash
python manage.py createsuperuser
```
Follow the prompts to create your admin username, email, and password.

### 6. Start the Development Server

```bash
python manage.py runserver
```

### 7. Access the Website

- Customer Website: http://localhost:8000/
- Admin Panel: http://localhost:8000/admin_panel/

## Quick Tour

### Customer Website

1. Browse the homepage to see featured products
2. Click on product categories to view products
3. Add products to your cart
4. Proceed to checkout to place an order

### Admin Panel

1. Log in with your superuser credentials
2. Explore the dashboard to see sales charts and statistics
3. Navigate to the Orders section to view and manage orders
4. Check the Payments section to process payments

## Documentation

For more detailed information, refer to these documentation files:

- [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) - Index of all documentation files
- [README.md](README.md) - Main project documentation
- [ADMIN_GUIDE.md](ADMIN_GUIDE.md) - Detailed guide for the admin panel
- [CUSTOMER_GUIDE.md](CUSTOMER_GUIDE.md) - Guide for the customer website

## Common Tasks

### Adding a New Product

1. Log in to the admin panel
2. Go to Inventory > Products
3. Click "Add Product"
4. Fill in the product details and save

### Processing an Order

1. Log in to the admin panel
2. Go to Orders
3. Click on an order to view details
4. Update the order status and save

### Viewing Sales Data

1. Log in to the admin panel
2. View the Sales Overview chart on the dashboard
3. Check the Top Selling Products chart for popular items

## Troubleshooting

### Server Won't Start

- Check that all dependencies are installed
- Ensure no other process is using port 8000
- Verify that migrations have been applied

### Can't Log In to Admin Panel

- Verify your superuser credentials
- Try resetting your password with `python manage.py changepassword <username>`

### Charts Not Displaying Data

- Ensure you have created some orders in the system
- Check the browser console for JavaScript errors

## Next Steps

After getting familiar with the basic functionality, explore these areas:

1. Customize product categories and inventory
2. Set up payment processing configurations
3. Explore the reporting features
4. Review the database models to understand the data structure

Refer to the [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) for links to more detailed documentation on each aspect of the system.