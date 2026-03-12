# Stripe Integration for Amal Foods

## Overview

This document provides instructions for setting up and using the Stripe payment integration for the Amal Foods e-commerce platform.

## Setup Instructions

### 1. Stripe Account Setup

1. Create a Stripe account at [https://stripe.com](https://stripe.com) if you don't have one already.
2. Navigate to the Developers section in your Stripe dashboard.
3. Obtain your API keys (Publishable Key and Secret Key).
4. Set up a webhook endpoint in your Stripe dashboard pointing to `https://your-domain.com/api/webhook/stripe/`.
5. Note the Webhook Signing Secret provided by Stripe.

### 2. Configuration

1. Update the following variables in `ec/settings.py` with your Stripe credentials:

```python
# Stripe Configuration
STRIPE_PUBLISHABLE_KEY = 'your_publishable_key'
STRIPE_SECRET_KEY = 'your_secret_key'
STRIPE_WEBHOOK_SECRET = 'your_webhook_secret'
STRIPE_API_VERSION = '2023-10-16'  # Use the latest API version
STRIPE_CURRENCY = 'usd'  # Change to your preferred currency
```

### 3. Testing the Integration

1. Run the development server: `python manage.py runserver`
2. Create a test account and add products to your cart
3. Proceed to checkout and select "Online Payment" as the payment method
4. You should be redirected to the Stripe checkout page
5. Use Stripe test cards to complete the payment:
   - Successful payment: 4242 4242 4242 4242
   - Failed payment: 4000 0000 0000 0002

## Features

### Payment Options

The integration supports two payment methods:

1. **Online Payment (Stripe)**: Securely process credit card payments through Stripe's checkout page.
2. **Cash on Delivery**: Allow customers to pay when their order is delivered.

### Order Management

- Orders are created with the selected payment method and stored in the database.
- For online payments, customers are redirected to Stripe's checkout page.
- Payment status is updated via webhooks for online payments.
- Admin panel provides a comprehensive view of orders and their payment status.

### Customer Experience

- Seamless checkout process with payment method selection.
- Order confirmation and payment success/failure pages.
- Order history showing payment status and order progress.

## Webhook Handling

The webhook handler (`api_views.py`) processes the following Stripe events:

- `checkout.session.completed`: Updates order payment status to "verified" when payment is successful.
- `payment_intent.succeeded`: Alternative event for confirming successful payments.
- `payment_intent.payment_failed`: Updates order payment status to "failed" when payment fails.

## Troubleshooting

### Common Issues

1. **Webhook Not Working**:
   - Ensure the webhook URL is correctly set up in your Stripe dashboard.
   - Verify the webhook secret is correctly configured in settings.
   - Check server logs for any errors in webhook processing.

2. **Payment Not Being Processed**:
   - Verify Stripe API keys are correct.
   - Ensure the checkout form is correctly submitting the payment method.
   - Check browser console for JavaScript errors.

3. **Redirect Issues**:
   - Ensure success and cancel URLs are correctly configured in the checkout session.
   - Verify that the domain in your Stripe dashboard matches your application domain.

### Testing in Development

For local development, you can use Stripe CLI to forward webhook events to your local server:

1. Install [Stripe CLI](https://stripe.com/docs/stripe-cli)
2. Run: `stripe listen --forward-to http://localhost:8000/api/webhook/stripe/`
3. Use the webhook signing secret provided by the CLI in your settings.

## Security Considerations

1. Never expose your Stripe Secret Key in client-side code.
2. Always verify webhook signatures to prevent fraudulent requests.
3. Use HTTPS in production to secure payment data transmission.
4. Regularly update the Stripe API version to benefit from security improvements.

## Additional Resources

- [Stripe Documentation](https://stripe.com/docs)
- [Stripe API Reference](https://stripe.com/docs/api)
- [Stripe Testing Guide](https://stripe.com/docs/testing)