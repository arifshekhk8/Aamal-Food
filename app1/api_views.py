from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.urls import reverse
import json
import stripe

from .models import Product, Customer, Cart, Order, OrderItem, Payment
from .stripe_utils import create_payment_intent, create_checkout_session, verify_payment_intent, verify_checkout_session

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY
stripe.api_version = settings.STRIPE_API_VERSION

@login_required
@require_POST
def create_order_api(request):
    """
    API endpoint to create a new order from cart items
    """
    try:
        # Get the customer
        customer = get_object_or_404(Customer, user=request.user)
        
        # Get cart items
        cart_items = Cart.objects.filter(user=request.user)
        
        if not cart_items.exists():
            return JsonResponse({
                'success': False,
                'error': 'Your cart is empty'
            }, status=400)
        
        # Calculate total amount
        total_amount = sum(item.quantity * item.product.discounted_price for item in cart_items)
        
        # Add shipping cost (if applicable)
        shipping_cost = 40  # Default shipping cost
        total_amount += shipping_cost
        
        # Get shipping details from request
        data = json.loads(request.body)
        shipping_address = data.get('shipping_address', customer.locality)
        shipping_city = data.get('shipping_city', customer.city)
        shipping_zipcode = data.get('shipping_zipcode', customer.zipcode)
        shipping_division = data.get('shipping_division', customer.division)
        notes = data.get('notes', '')
        payment_method = data.get('payment_method', 'online')
        
        # Create the order
        order = Order.objects.create(
            customer=customer,
            total_amount=total_amount,
            shipping_address=shipping_address,
            shipping_city=shipping_city,
            shipping_zipcode=shipping_zipcode,
            shipping_division=shipping_division,
            notes=notes,
            status='pending'
        )
        
        # Create order items from cart items
        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.discounted_price
            )
        
        # Handle payment method
        if payment_method == 'cash_on_delivery':
            # Create a payment record for COD
            payment = Payment.objects.create(
                order=order,
                amount=total_amount,
                payment_method='cash_on_delivery',
                payment_status='pending'
            )
            
            # Update order status
            order.status = 'confirmed'
            order.save()
            
            # Clear the cart
            cart_items.delete()
            
            return JsonResponse({
                'success': True,
                'order_id': order.id,
                'message': 'Order placed successfully with Cash on Delivery'
            })
        elif not settings.STRIPE_SECRET_KEY:
            # No real gateway configured: use the built-in sandbox gateway.
            Payment.objects.create(
                order=order,
                amount=total_amount,
                payment_method='online',
                payment_status='pending',
            )
            return JsonResponse({
                'success': True,
                'order_id': order.id,
                'checkout_url': reverse('demo_payment', args=[order.id]),
            })
        else:
            # For online payment, create a Stripe checkout session
            checkout_result = create_checkout_session(order, request)

            if checkout_result['success']:
                # Create a payment record
                payment = Payment.objects.create(
                    order=order,
                    amount=total_amount,
                    payment_method='online',
                    payment_status='pending',
                    stripe_checkout_id=checkout_result['checkout_id']
                )
                
                # Clear the cart
                cart_items.delete()
                
                return JsonResponse({
                    'success': True,
                    'order_id': order.id,
                    'checkout_url': checkout_result['checkout_url']
                })
            else:
                # If checkout session creation failed, delete the order
                order.delete()
                
                return JsonResponse({
                    'success': False,
                    'error': checkout_result['error']
                }, status=400)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@require_GET
def get_order_api(request, order_id):
    """
    API endpoint to get order details
    """
    try:
        order = get_object_or_404(Order, id=order_id, customer__user=request.user)
        
        # Get order items
        order_items = []
        for item in order.orderitem_set.all():
            order_items.append({
                'id': item.id,
                'product_id': item.product.id,
                'product_name': item.product.title,
                'quantity': item.quantity,
                'price': float(item.price),
                'total': float(item.quantity * item.price)
            })
        
        # Get payment info
        payment = order.payments.first()
        payment_info = None
        if payment:
            payment_info = {
                'id': payment.id,
                'amount': float(payment.amount),
                'method': payment.payment_method,
                'status': payment.payment_status,
                'created_at': payment.created_at.isoformat()
            }
        
        return JsonResponse({
            'success': True,
            'order': {
                'id': order.id,
                'status': order.status,
                'total_amount': float(order.total_amount),
                'payment_status': order.payment_status,
                'created_at': order.created_at.isoformat(),
                'shipping_address': order.shipping_address,
                'shipping_city': order.shipping_city,
                'shipping_zipcode': order.shipping_zipcode,
                'shipping_division': order.shipping_division,
                'notes': order.notes,
                'items': order_items,
                'payment': payment_info
            }
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@require_GET
def get_orders_api(request):
    """
    API endpoint to get all orders for the current user
    """
    try:
        orders = Order.objects.filter(customer__user=request.user).order_by('-created_at')
        
        orders_list = []
        for order in orders:
            # Get payment info
            payment = order.payments.first()
            payment_info = None
            if payment:
                payment_info = {
                    'id': payment.id,
                    'amount': float(payment.amount),
                    'method': payment.payment_method,
                    'status': payment.payment_status
                }
            
            orders_list.append({
                'id': order.id,
                'status': order.status,
                'total_amount': float(order.total_amount),
                'payment_status': order.payment_status,
                'created_at': order.created_at.isoformat(),
                'items_count': order.orderitem_set.count(),
                'payment': payment_info
            })
        
        return JsonResponse({
            'success': True,
            'orders': orders_list
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
@require_POST
def stripe_webhook(request):
    """
    Webhook endpoint for Stripe events
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        # Invalid payload
        return JsonResponse({'error': str(e)}, status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return JsonResponse({'error': str(e)}, status=400)
    
    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        
        # Get the order ID from metadata
        order_id = session.get('metadata', {}).get('order_id')
        if order_id:
            try:
                # Get the order
                order = Order.objects.get(id=order_id)
                
                # Get or create payment
                payment, created = Payment.objects.get_or_create(
                    stripe_checkout_id=session.id,
                    defaults={
                        'order': order,
                        'amount': order.total_amount,
                        'payment_method': 'online',
                        'payment_status': 'pending'
                    }
                )
                
                # Update payment status
                payment.payment_status = 'verified'
                payment.stripe_payment_intent_id = session.payment_intent
                payment.save()
                
                # Update order status
                order.status = 'confirmed'
                order.payment_status = 'verified'
                order.save()
            except Order.DoesNotExist:
                return JsonResponse({'error': 'Order not found'}, status=404)
            except Exception as e:
                return JsonResponse({'error': str(e)}, status=500)
    
    elif event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        
        # Get the payment with this payment intent ID
        try:
            payment = Payment.objects.get(stripe_payment_intent_id=payment_intent.id)
            
            # Update payment status
            payment.payment_status = 'verified'
            payment.save()
            
            # Update order status
            order = payment.order
            order.payment_status = 'verified'
            order.save()
        except Payment.DoesNotExist:
            # Payment not found, might be handled by checkout.session.completed
            pass
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    elif event['type'] == 'payment_intent.payment_failed':
        payment_intent = event['data']['object']
        
        # Get the payment with this payment intent ID
        try:
            payment = Payment.objects.get(stripe_payment_intent_id=payment_intent.id)
            
            # Update payment status
            payment.payment_status = 'failed'
            payment.save()
            
            # Update order status
            order = payment.order
            order.payment_status = 'failed'
            order.save()
        except Payment.DoesNotExist:
            # Payment not found
            pass
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    # Return a response to acknowledge receipt of the event
    return JsonResponse({'status': 'success'})

@login_required
@require_GET
def payment_success_api(request):
    """
    API endpoint for successful payment
    """
    session_id = request.GET.get('session_id')
    order_id = request.GET.get('order_id')
    
    if not session_id or not order_id:
        return JsonResponse({
            'success': False,
            'error': 'Missing session_id or order_id'
        }, status=400)
    
    try:
        # Verify the checkout session
        verify_result = verify_checkout_session(session_id)
        
        if not verify_result['success']:
            return JsonResponse({
                'success': False,
                'error': verify_result['error']
            }, status=400)
        
        # Get the order
        order = get_object_or_404(Order, id=order_id, customer__user=request.user)
        
        # Get or update the payment
        payment, created = Payment.objects.get_or_create(
            stripe_checkout_id=session_id,
            defaults={
                'order': order,
                'amount': verify_result['amount'],
                'payment_method': 'online',
                'payment_status': 'pending'
            }
        )
        
        # Update payment status based on verification result
        if verify_result['status'] == 'succeeded':
            payment.payment_status = 'verified'
            payment.stripe_payment_intent_id = verify_result['payment_intent_id']
            payment.save()
            
            # Update order status
            order.status = 'confirmed'
            order.payment_status = 'verified'
            order.save()
            
            return JsonResponse({
                'success': True,
                'order_id': order.id,
                'message': 'Payment successful'
            })
        else:
            payment.payment_status = 'failed'
            payment.save()
            
            return JsonResponse({
                'success': False,
                'error': f"Payment not successful. Status: {verify_result['status']}"
            }, status=400)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@require_GET
def payment_cancel_api(request):
    """
    API endpoint for canceled payment
    """
    order_id = request.GET.get('order_id')
    
    if not order_id:
        return JsonResponse({
            'success': False,
            'error': 'Missing order_id'
        }, status=400)
    
    try:
        # Get the order
        order = get_object_or_404(Order, id=order_id, customer__user=request.user)
        
        # Update order status
        order.status = 'canceled'
        order.save()
        
        # Update payment status if exists
        payment = order.payments.first()
        if payment:
            payment.payment_status = 'failed'
            payment.save()
        
        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'message': 'Payment canceled'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)