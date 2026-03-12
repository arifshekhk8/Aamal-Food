# Amal Foods Admin Panel Guide

## Overview

This guide provides step-by-step instructions for using the Amal Foods admin panel. The admin panel allows you to manage orders, process payments, track inventory, and view sales analytics.

## Accessing the Admin Panel

1. Start the development server: `python manage.py runserver`
2. Navigate to: http://localhost:8000/admin_panel/
3. Log in with your admin credentials

## Dashboard

The dashboard is the main landing page of the admin panel and provides an overview of your business performance.

### Key Features

1. **Sales Overview Chart**
   - Shows sales data for the last 7 days
   - Helps track daily sales performance
   - Updates automatically with new orders

2. **Top Selling Products Chart**
   - Displays the 5 best-selling products by quantity
   - Helps identify popular products
   - Updates automatically with new orders

3. **Quick Stats**
   - Total orders
   - Total revenue
   - Pending orders
   - Pending payments

4. **Recent Orders**
   - List of the most recent orders
   - Quick access to order details

## Order Management

The order management section allows you to view and process customer orders.

### Viewing Orders

1. Click on "Orders" in the sidebar
2. View all orders with basic information (order ID, customer, date, amount, status)
3. Use filters to narrow down orders by status, date, or customer

### Processing an Order

1. Click on an order to view details
2. Review order items, shipping address, and payment information
3. Update order status using the dropdown menu:
   - Pending: Order received but not processed
   - Processing: Order is being prepared
   - Shipped: Order has been shipped
   - Delivered: Order has been delivered
   - Cancelled: Order has been cancelled
4. Add notes to the order if needed
5. Click "Save" to update the order

## Payment Management

The payment management section allows you to track and process payments.

### Viewing Payments

1. Click on "Payments" in the sidebar
2. View all payments with basic information (payment ID, order ID, amount, method, status)
3. Use filters to narrow down payments by status, date, or method

### Processing a Payment

1. Click on a payment to view details
2. Review payment information, including order details
3. Update payment status using the dropdown menu:
   - Pending: Payment initiated but not confirmed
   - Completed: Payment successfully processed
   - Failed: Payment processing failed
   - Refunded: Payment has been refunded
4. For cash on delivery payments, mark as "Completed" when payment is received
5. Click "Save" to update the payment

### Generating a Receipt

1. Navigate to the payment details page
2. Click "Generate Receipt" button
3. The system will generate a PDF receipt
4. Download or print the receipt as needed

## Inventory Management

The inventory management section allows you to manage products and stock levels.

### Viewing Products

1. Click on "Inventory" in the sidebar
2. View all products with basic information (product ID, name, category, price, stock)
3. Use filters to narrow down products by category, price range, or stock level

### Adding a New Product

1. Click "Add Product" button
2. Fill in the product details:
   - Title
   - Description
   - Category
   - Price
   - Stock quantity
   - Images
3. Click "Save" to add the product

### Updating a Product

1. Click on a product to view details
2. Update product information as needed
3. Click "Save" to update the product

### Managing Stock

1. Navigate to the product details page
2. Update the stock quantity
3. Add a note about the stock update if needed
4. Click "Save" to update the stock

## Customer Management

The customer management section allows you to view and manage customer information.

### Viewing Customers

1. Click on "Customers" in the sidebar
2. View all customers with basic information (customer ID, name, email, orders)
3. Use filters to narrow down customers by registration date or order count

### Viewing Customer Details

1. Click on a customer to view details
2. Review customer information, including contact details and order history
3. View all orders placed by the customer

## Staff Management

The staff management section allows you to manage staff accounts and permissions.

### Viewing Staff

1. Click on "Staff" in the sidebar
2. View all staff members with basic information (staff ID, name, role, status)

### Adding a New Staff Member

1. Click "Add Staff" button
2. Fill in the staff details:
   - Name
   - Email
   - Password
   - Role
   - Permissions
3. Click "Save" to add the staff member

### Updating Staff Information

1. Click on a staff member to view details
2. Update staff information as needed
3. Click "Save" to update the staff member

## Reports

The reports section provides various business reports and analytics.

### Sales Reports

1. Click on "Reports" in the sidebar
2. Select "Sales Report" from the dropdown
3. Set the date range for the report
4. View sales data by day, week, or month
5. Export the report as CSV or PDF if needed

### Product Reports

1. Click on "Reports" in the sidebar
2. Select "Product Report" from the dropdown
3. Set the date range for the report
4. View product performance data
5. Export the report as CSV or PDF if needed

## Settings

The settings section allows you to configure various aspects of the admin panel.

### General Settings

1. Click on "Settings" in the sidebar
2. Update general settings as needed:
   - Store information
   - Currency
   - Tax rates
   - Shipping options

### User Settings

1. Click on "Settings" in the sidebar
2. Select "User Settings" from the dropdown
3. Update your account information:
   - Name
   - Email
   - Password
   - Profile picture

## Troubleshooting

### Common Issues

1. **Charts not loading**
   - Check browser console for JavaScript errors
   - Refresh the page
   - Ensure you have orders in the database

2. **Payment processing errors**
   - Check payment gateway settings
   - Verify API keys are correct
   - Check server logs for detailed error messages

3. **Order status not updating**
   - Ensure you have the necessary permissions
   - Check database connectivity
   - Try refreshing the page

### Getting Help

If you encounter any issues that you cannot resolve, please contact the development team for assistance.