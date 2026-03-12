# Amal Foods Database Models Reference

## Overview

This document provides a detailed reference of the database models used in the Amal Foods application. Understanding these models is essential for working with the application's data structure.

## Core Models

### User

The built-in Django User model, extended with additional fields.

**Fields:**
- `id` - Primary key
- `username` - Username for login
- `email` - Email address
- `password` - Hashed password
- `first_name` - User's first name
- `last_name` - User's last name
- `is_staff` - Boolean indicating if user is staff
- `is_active` - Boolean indicating if user account is active
- `date_joined` - Date and time when user joined

### Customer

Extends the User model with additional customer-specific information.

**Fields:**
- `user` - One-to-One relationship with User model
- `phone` - Customer's phone number
- `address` - Customer's default address
- `city` - Customer's city
- `state` - Customer's state/province
- `zipcode` - Customer's postal/zip code
- `country` - Customer's country

**Relationships:**
- One-to-One with User
- One-to-Many with Order (a customer can have multiple orders)

### Product

Stores information about products available for purchase.

**Fields:**
- `id` - Primary key
- `title` - Product name
- `description` - Detailed product description
- `price` - Product price
- `discount_price` - Discounted price (if applicable)
- `category` - Foreign key to Category model
- `image` - Product image
- `stock` - Current stock quantity
- `available` - Boolean indicating if product is available
- `created_at` - Date and time when product was created
- `updated_at` - Date and time when product was last updated

**Relationships:**
- Many-to-One with Category
- One-to-Many with OrderItem (a product can be in multiple order items)

### Category

Stores product categories.

**Fields:**
- `id` - Primary key
- `name` - Category name
- `description` - Category description
- `image` - Category image

**Relationships:**
- One-to-Many with Product (a category can have multiple products)

### Order

Stores information about customer orders.

**Fields:**
- `id` - Primary key
- `customer` - Foreign key to Customer model
- `created_at` - Date and time when order was created
- `updated_at` - Date and time when order was last updated
- `status` - Order status (pending, processing, shipped, delivered, cancelled)
- `total_amount` - Total order amount
- `shipping_address` - Foreign key to ShippingAddress model
- `payment` - One-to-One relationship with Payment model
- `tracking_number` - Shipping tracking number (if applicable)

**Relationships:**
- Many-to-One with Customer
- One-to-Many with OrderItem (an order can have multiple items)
- One-to-One with Payment
- Many-to-One with ShippingAddress

### OrderItem

Stores individual items within an order.

**Fields:**
- `id` - Primary key
- `order` - Foreign key to Order model
- `product` - Foreign key to Product model
- `quantity` - Quantity of the product
- `price` - Price at the time of purchase
- `total` - Total price (quantity * price)

**Relationships:**
- Many-to-One with Order
- Many-to-One with Product

### Payment

Stores payment information for orders.

**Fields:**
- `id` - Primary key
- `order` - One-to-One relationship with Order model
- `amount` - Payment amount
- `method` - Payment method (credit card, PayPal, cash on delivery)
- `status` - Payment status (pending, completed, failed, refunded)
- `transaction_id` - Payment gateway transaction ID (if applicable)
- `created_at` - Date and time when payment was created
- `updated_at` - Date and time when payment was last updated

**Relationships:**
- One-to-One with Order

### ShippingAddress

Stores shipping addresses for orders.

**Fields:**
- `id` - Primary key
- `customer` - Foreign key to Customer model
- `address` - Street address
- `city` - City
- `state` - State/province
- `zipcode` - Postal/zip code
- `country` - Country
- `is_default` - Boolean indicating if this is the default shipping address

**Relationships:**
- Many-to-One with Customer
- One-to-Many with Order (an address can be used for multiple orders)

## Admin Models

### Staff

Stores information about staff members.

**Fields:**
- `user` - One-to-One relationship with User model
- `role` - Staff role (manager, sales, support, etc.)
- `department` - Department (sales, marketing, support, etc.)
- `hire_date` - Date when staff member was hired

**Relationships:**
- One-to-One with User

### Inventory

Stores inventory information for products.

**Fields:**
- `product` - One-to-One relationship with Product model
- `quantity` - Current stock quantity
- `low_stock_threshold` - Threshold for low stock alerts
- `last_restock_date` - Date of last restock
- `restock_quantity` - Quantity added during last restock

**Relationships:**
- One-to-One with Product
- One-to-Many with InventoryLog (an inventory can have multiple logs)

### InventoryLog

Stores history of inventory changes.

**Fields:**
- `id` - Primary key
- `inventory` - Foreign key to Inventory model
- `quantity_change` - Change in quantity (positive for additions, negative for reductions)
- `reason` - Reason for change (restock, sale, return, adjustment)
- `created_at` - Date and time when log was created
- `staff` - Foreign key to Staff model (who made the change)

**Relationships:**
- Many-to-One with Inventory
- Many-to-One with Staff

### PaymentVerification

Stores payment verification records.

**Fields:**
- `id` - Primary key
- `payment` - One-to-One relationship with Payment model
- `verified_by` - Foreign key to Staff model
- `verified_at` - Date and time when payment was verified
- `notes` - Verification notes

**Relationships:**
- One-to-One with Payment
- Many-to-One with Staff

## Database Relationships Diagram

```
User <-- Customer
       |
       v
Order <-- OrderItem <-- Product <-- Category
  |         |
  v         v
Payment    Product
  |
  v
PaymentVerification <-- Staff
  ^
  |
User
```

## Query Examples

### Get all orders for a customer

```python
orders = Order.objects.filter(customer=customer)
```

### Get all items in an order

```python
order_items = OrderItem.objects.filter(order=order)
```

### Get total sales for a time period

```python
from django.db.models import Sum
from datetime import datetime, timedelta

start_date = datetime.now() - timedelta(days=30)
end_date = datetime.now()

total_sales = Order.objects.filter(
    created_at__gte=start_date,
    created_at__lte=end_date,
    status='delivered'
).aggregate(Sum('total_amount'))
```

### Get top selling products

```python
from django.db.models import Sum

top_products = OrderItem.objects.values(
    'product__title'
).annotate(
    total_quantity=Sum('quantity')
).order_by('-total_quantity')[:5]
```

## Model Validation

Each model includes validation to ensure data integrity:

- Price fields must be positive
- Required fields cannot be empty
- Email addresses must be valid
- Phone numbers must match the expected format
- Status fields must be one of the predefined choices

## Database Migrations

When making changes to models:

1. Update the model definition in the appropriate `models.py` file
2. Create migrations: `python manage.py makemigrations`
3. Apply migrations: `python manage.py migrate`

## Best Practices

1. Always use model methods and properties instead of direct attribute access when logic is involved
2. Use Django's ORM features (filters, aggregations, annotations) for efficient queries
3. Define `__str__` methods for all models to improve readability in the admin interface
4. Use related_name attributes for reverse relationships to make queries more intuitive
5. Add indexes to fields that are frequently used in filters and lookups