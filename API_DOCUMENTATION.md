# Amal Foods API Documentation

## Overview

This document provides information about the API endpoints available for the Amal Foods e-commerce platform, focusing on order management and payment processing with Stripe integration.

## Base URL

All API endpoints are relative to the base URL of your deployment.

## Authentication

Currently, the API does not require authentication tokens. It relies on Django's session-based authentication for user-specific operations.

## API Endpoints

### Order Management

#### Create Order

- **URL**: `/api/create-order/`
- **Method**: `POST`
- **Description**: Creates a new order with the provided details
- **Request Body**:
  ```json
  {
    "shipping_address_id": 1,
    "payment_method": "online",
    "order_notes": "Please deliver before noon"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "order_id": 123,
    "redirect_url": "https://checkout.stripe.com/pay/cs_test_xxx" // Only for online payments
  }
  ```

#### Get Order Details

- **URL**: `/api/order/<order_id>/`
- **Method**: `GET`
- **Description**: Retrieves details of a specific order
- **Response**:
  ```json
  {
    "id": 123,
    "customer": {
      "id": 1,
      "name": "John Doe",
      "email": "john@example.com"
    },
    "items": [
      {
        "product": "Product Name",
        "quantity": 2,
        "price": 25.00
      }
    ],
    "total_amount": 50.00,
    "status": "Pending",
    "payment_method": "online",
    "payment_status": "pending",
    "created_at": "2023-09-10T12:00:00Z"
  }
  ```

### Payment Processing

#### Stripe Webhook

- **URL**: `/api/webhook/stripe/`
- **Method**: `POST`
- **Description**: Handles Stripe webhook events for payment status updates
- **Headers**:
  - `Stripe-Signature`: Signature provided by Stripe to verify the webhook
- **Response**: `200 OK` on successful processing

#### Payment Success

- **URL**: `/api/payment/success/`
- **Method**: `GET`
- **Description**: Endpoint for redirecting users after successful payment
- **Query Parameters**:
  - `order_id`: ID of the order that was paid for
- **Response**: Redirects to the order details page

#### Payment Cancel

- **URL**: `/api/payment/cancel/`
- **Method**: `GET`
- **Description**: Endpoint for redirecting users after cancelled payment
- **Query Parameters**:
  - `order_id`: ID of the order with cancelled payment
- **Response**: Redirects to the checkout page

## Payment Methods

### Online Payment (Stripe)

When a user selects "Online Payment" as the payment method, they will be redirected to Stripe's checkout page to complete the payment securely. After payment processing, they will be redirected back to the application based on the payment result.

### Cash on Delivery

When a user selects "Cash on Delivery" as the payment method, the order will be created with a pending payment status. The payment will be marked as verified upon delivery and cash collection.

## Testing

### Stripe Test Cards

For testing Stripe payments in the development environment, you can use the following test cards:

- **Successful Payment**: 4242 4242 4242 4242
- **Failed Payment**: 4000 0000 0000 0002

Use any future expiration date, any 3-digit CVC, and any postal code.

## Error Handling

API errors are returned with appropriate HTTP status codes and error messages in the response body:

```json
{
  "success": false,
  "error": "Error message describing what went wrong"
}
```

Common error codes:
- `400 Bad Request`: Invalid input data
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server-side error

## Implementation Notes

- The Stripe integration uses the latest API version specified in the settings.
- Webhook events are verified using the Stripe-Signature header to ensure they come from Stripe.
- All payment amounts are in the currency specified in the settings (default: USD).