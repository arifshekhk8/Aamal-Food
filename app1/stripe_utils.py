import stripe
from django.conf import settings
from django.urls import reverse
from decimal import Decimal

# Initialize Stripe with the API key
stripe.api_key = settings.STRIPE_SECRET_KEY
stripe.api_version = settings.STRIPE_API_VERSION

def create_payment_intent(order, request=None):
    """
    Create a Stripe PaymentIntent for an order
    """
    try:
        # Calculate amount in cents (Stripe requires amount in smallest currency unit)
        amount = int(order.total_amount * 100)
        
        # Create a PaymentIntent
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=settings.STRIPE_CURRENCY,
            metadata={
                'order_id': order.id,
                'customer_id': order.customer.id,
            },
            description=f"Payment for Order #{order.id}",
        )
        
        return {
            'client_secret': intent.client_secret,
            'payment_intent_id': intent.id,
            'success': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'success': False
        }

def create_checkout_session(order, request):
    """
    Create a Stripe Checkout Session for an order
    """
    try:
        # Get order items to display in Stripe Checkout
        line_items = []
        for item in order.get_order_items:
            line_items.append({
                'price_data': {
                    'currency': settings.STRIPE_CURRENCY,
                    'product_data': {
                        'name': item.product.title,
                        'description': item.product.description[:255] if item.product.description else '',
                        'images': [request.build_absolute_uri(item.product.product_image.url)] if item.product.product_image else [],
                    },
                    'unit_amount': int(item.price * 100),  # Convert to cents
                },
                'quantity': item.quantity,
            })
        
        # Add the shipping cost so the Stripe charge matches order.total_amount
        # (Order has no shipping_cost field — the fixed fee is applied at checkout).
        # order.total_amount may still be a plain float in memory right after
        # .create(), while OrderItem.price loads from the DB as Decimal, so
        # normalize both through Decimal(str(...)) before subtracting.
        items_subtotal = sum(
            (item.quantity * item.price for item in order.get_order_items), Decimal('0')
        )
        shipping_cost = Decimal(str(order.total_amount)) - items_subtotal
        if shipping_cost > 0:
            line_items.append({
                'price_data': {
                    'currency': settings.STRIPE_CURRENCY,
                    'product_data': {
                        'name': 'Shipping',
                        'description': 'Shipping cost',
                    },
                    'unit_amount': int(shipping_cost * 100),  # Convert to cents
                },
                'quantity': 1,
            })
        
        # Create the checkout session
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            success_url=request.build_absolute_uri(reverse('payment_success')) + f'?session_id={{CHECKOUT_SESSION_ID}}&order_id={order.id}',
            cancel_url=request.build_absolute_uri(reverse('payment_cancel')) + f'?order_id={order.id}',
            metadata={
                'order_id': order.id,
                'customer_id': order.customer.id,
            },
            # No shipping_address_collection: the customer already gave a
            # shipping address on our own checkout page before reaching Stripe.
        )
        
        return {
            'checkout_url': checkout_session.url,
            'checkout_id': checkout_session.id,
            'success': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'success': False
        }

def verify_payment_intent(payment_intent_id):
    """
    Verify a payment intent's status
    """
    try:
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        return {
            'status': intent.status,
            'amount': Decimal(intent.amount) / 100,  # Convert from cents to dollars
            'success': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'success': False
        }

def verify_checkout_session(session_id):
    """
    Verify a checkout session's status
    """
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        payment_intent = stripe.PaymentIntent.retrieve(session.payment_intent)
        
        return {
            'status': payment_intent.status,
            'amount': Decimal(payment_intent.amount) / 100,  # Convert from cents to dollars
            'payment_intent_id': payment_intent.id,
            'success': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'success': False
        }

def refund_payment(payment_intent_id, amount=None):
    """
    Refund a payment
    """
    try:
        refund_params = {'payment_intent': payment_intent_id}
        
        # If amount is provided, add it to the refund parameters
        if amount is not None:
            refund_params['amount'] = int(amount * 100)  # Convert to cents
        
        refund = stripe.Refund.create(**refund_params)
        
        return {
            'refund_id': refund.id,
            'status': refund.status,
            'success': True
        }
    except Exception as e:
        return {
            'error': str(e),
            'success': False
        }