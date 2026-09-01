from django.db.models import Count
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from .models import Product, Customer, Cart, Order, OrderItem, Payment, Wishlist
from .forms import CustomerProfileForm, CustomerRegistrationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator



# ---------------------------------------------------------------------------
# Payment gateways (real sandbox/test integrations — Stripe + SSLCommerz).
#
# Both gateways follow the same shape: the Order and its (pending) Payment
# are created in checkout.post() *before* the customer is redirected to the
# gateway, so the success/fail/cancel callbacks only ever update an existing
# record instead of re-deriving the order from the session cart.
# ---------------------------------------------------------------------------

import uuid
import requests

from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt


def _param(request, name):
    """SSLCommerz redirects the customer's browser back to success/fail/cancel
    via a POST (an auto-submitting form), while Stripe uses a plain GET
    redirect with query params — so callbacks must check both."""
    return request.POST.get(name) or request.GET.get(name)


@csrf_exempt
def payment_success(request):
    # ---- Stripe ------------------------------------------------------------
    session_id = _param(request, "session_id")
    order_id = _param(request, "order_id")
    if session_id and order_id:
        try:
            from .stripe_utils import verify_checkout_session
            verify_result = verify_checkout_session(session_id)
            order = Order.objects.filter(id=order_id).first()
            payment = Payment.objects.filter(stripe_checkout_id=session_id).first()

            if not verify_result['success'] or not order or not payment:
                if payment:
                    payment.payment_status = 'failed'
                    payment.save()
                messages.error(request, f"Payment verification failed: {verify_result.get('error', 'Payment record not found')}")
                return redirect("checkout")

            payment.payment_status = 'verified'
            payment.stripe_payment_intent_id = verify_result.get('payment_intent_id')
            payment.save()

            # Payment is confirmed by Stripe itself, so the order moves straight
            # to "confirmed" — the admin only manages delivery from here on.
            order.status = 'confirmed'
            order.payment_status = 'verified'
            order.save()

            Cart.objects.filter(user=order.customer.user).delete()
            messages.success(request, "Payment successful! Your order has been confirmed.")
            return redirect("orders")
        except Exception as e:
            messages.error(request, f"Error processing payment: {str(e)}")
            return redirect("checkout")

    # ---- SSLCommerz ----------------------------------------------------------
    val_id = _param(request, "val_id")
    tran_id = _param(request, "tran_id")
    if val_id and tran_id:
        params = {
            "val_id": val_id,
            "store_id": settings.SSLCZ["store_id"],
            "store_passwd": settings.SSLCZ["store_pass"],
            "format": "json",
        }
        validation_url = "https://sandbox.sslcommerz.com/validator/api/validationserverAPI.php"
        try:
            result = requests.get(validation_url, params=params).json()
        except Exception as e:
            messages.error(request, f"Payment validation failed: {str(e)}")
            return redirect("checkout")

        payment = Payment.objects.filter(transaction_id=tran_id).first()
        if result.get("status") not in ("VALID", "VALIDATED") or not payment or not payment.order:
            if payment:
                payment.payment_status = 'failed'
                payment.save()
            messages.error(request, "Payment could not be validated.")
            return redirect("checkout")

        payment.payment_status = "verified"
        payment.save()

        order = payment.order
        order.status = 'confirmed'
        order.payment_status = 'verified'
        order.save()

        Cart.objects.filter(user=order.customer.user).delete()
        messages.success(request, "Payment successful! Your order has been confirmed.")
        return redirect("orders")

    messages.error(request, "Invalid payment response.")
    return redirect("checkout")


@csrf_exempt
def payment_ipn(request):
    # SSLCommerz server-to-server notification — logged for visibility only;
    # the browser-facing payment_success view is what actually confirms orders.
    if request.method == "POST":
        print(request.POST)
    return HttpResponse("IPN received")


@csrf_exempt
def payment_fail(request):
    tran_id = _param(request, "tran_id")
    payment = Payment.objects.filter(transaction_id=tran_id).first()
    if payment:
        payment.payment_status = "failed"
        payment.save()
    messages.error(request, "Payment failed. Please try again — your cart has been kept.")
    return redirect("checkout")


@csrf_exempt
def payment_cancel(request):
    # Stripe cancel: order_id is in the query string.
    order_id = _param(request, "order_id")
    if order_id:
        order = Order.objects.filter(id=order_id).first()
        if order:
            payment = order.payments.first()
            if payment:
                payment.payment_status = 'failed'
                payment.save()
        messages.error(request, "Payment was canceled. You can try again or choose a different payment method.")
        return redirect("checkout")

    # SSLCommerz cancel: tran_id is in the query string.
    tran_id = _param(request, "tran_id")
    if tran_id:
        payment = Payment.objects.filter(transaction_id=tran_id).first()
        if payment:
            payment.payment_status = "failed"
            payment.save()
        messages.error(request, "Payment cancelled. You can try again or choose a different payment method.")
        return redirect("checkout")

    messages.error(request, "Invalid payment cancellation request.")
    return redirect("checkout")










@login_required
def home(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    # Featured products for the homepage showcase (one sweep of the newest items).
    featured_products = Product.objects.all().order_by('-id')[:8]
    return render(request, 'app/home.html',locals())

@login_required
def about(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    return render(request, 'app/about.html',locals())

@login_required
def contact(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    return render(request, 'app/contact.html',locals())

@method_decorator(login_required, name='dispatch')
class CategoryView(View):
    def get(self, request, val):
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        product = Product.objects.filter(category=val)
        title = Product.objects.filter(category=val).values('title')
        return render(request, 'app/category.html',locals())

@method_decorator(login_required, name='dispatch')
class CategoryTitle(View):
    def get(self, request, val):
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        product = Product.objects.filter(title=val)
        # Guard against an unmatched title (empty queryset) to avoid an IndexError.
        first_match = product.first()
        if first_match:
            title = Product.objects.filter(category=first_match.category).values('title')
        else:
            title = Product.objects.none()
        return render(request, 'app/category.html', locals())

@method_decorator(login_required, name='dispatch')
class ProductDetail(View):
    def get(self,request, pk):
        product = get_object_or_404(Product, pk=pk)
        wishlist = Wishlist.objects.filter(Q(product=product) & Q(user=request.user))
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        return render(request, 'app/productdetail.html', locals())

class CustomerRegistrationView(View):
    def get(self, request):
        form = CustomerRegistrationForm()
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        return render(request, 'app/customerregistration.html', locals())  
    def post(self, request):
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Congratulations! You have registered successfully.')
            
        else:
            messages.warning(request, 'Invalid registration. Please correct the errors below.')
        return render(request, 'app/customerregistration.html', locals())

@method_decorator(login_required, name='dispatch')
class ProfileView(View):
    def get(self, request):
        form = CustomerProfileForm()
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        return render(request, 'app/profile.html', locals())
    def post(self, request):
        form = CustomerProfileForm(request.POST)
        if form.is_valid():
            user = request.user
            name = form.cleaned_data['name']
            division = form.cleaned_data['division']
            city = form.cleaned_data['city']
            mobile = form.cleaned_data['mobile']
            zipcode = form.cleaned_data['zipcode']

            reg = Customer(user=user, name=name, division=division, city=city, mobile=mobile, zipcode=zipcode)
            reg.save()
            messages.success(request, 'Profile updated successfully.')
        else:
            messages.error(request, 'Error updating profile. Please correct the errors below.')
        return render(request, 'app/profile.html', locals())  

@login_required
def address(request):
    add = Customer.objects.filter(user=request.user)
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    return render(request, 'app/address.html', locals())    

@method_decorator(login_required, name='dispatch')
class updateAddress(View):
    def get(self, request, pk):
        add = Customer.objects.get(pk=pk)
        form = CustomerProfileForm(instance=add)
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        return render(request, 'app/updateAddress.html', locals())
    
    def post(self, request, pk):
        form = CustomerProfileForm(request.POST)
        if form.is_valid():
            add = Customer.objects.get(pk=pk)
            add.name = form.cleaned_data['name']
            add.division = form.cleaned_data['division']
            add.city = form.cleaned_data['city']
            add.mobile = form.cleaned_data['mobile']
            add.zipcode = form.cleaned_data['zipcode']
            add.save()
            messages.success(request, 'Address updated successfully.')
            
        else:
            messages.error(request, 'Error updating address. Please correct the errors below.')
        return redirect('address')

@login_required
def add_to_cart(request):
    user = request.user
    product_id = request.GET.get('prod_id')
    product = get_object_or_404(Product, id=product_id)
    cart_item, created = Cart.objects.get_or_create(user=user, product=product)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    return redirect('/cart')

@login_required
def show_cart(request):
    user = request.user
    cart = Cart.objects.filter(user=user)
    amount = 0
    for p in cart:
        value = p.quantity * p.product.discounted_price
        amount += value
    totalamount = amount + 40  # Assuming a fixed shipping cost of 40
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    return render(request, 'app/addtocart.html', locals())

SHIPPING_COST = 40  # Fixed shipping cost (Tk.)


@method_decorator(login_required, name='dispatch')
class checkout(View):
    def get(self, request):
        user = request.user
        totalitem = len(Cart.objects.filter(user=user))
        wishitem = len(Wishlist.objects.filter(user=user))
        add = Customer.objects.filter(user=user)
        cart_items = Cart.objects.filter(user=user)
        amount = 0
        for p in cart_items:
            amount += p.quantity * p.product.discounted_price
        totalamount = amount + SHIPPING_COST
        return render(request, 'app/checkout.html', locals())

    def post(self, request):
        """Server-side order placement so the button never depends on a fragile
        client-side script. Supports Cash-on-Delivery and real Stripe /
        SSLCommerz sandbox checkout."""
        user = request.user
        cart_items = Cart.objects.filter(user=user)
        if not cart_items.exists():
            messages.error(request, "Your cart is empty.")
            return redirect('showcart')

        custid = request.POST.get('custid')
        customer = None
        if custid:
            customer = Customer.objects.filter(id=custid, user=user).first()
        if customer is None:
            customer = Customer.objects.filter(user=user).first()
        if customer is None:
            messages.error(request, "Please add a shipping address before placing an order.")
            return redirect('address')

        payment_method = request.POST.get('payment_method', 'stripe')
        notes = request.POST.get('notes', '')

        amount = 0
        for ci in cart_items:
            amount += ci.quantity * ci.product.discounted_price
        total_amount = amount + SHIPPING_COST

        order = Order.objects.create(
            customer=customer,
            total_amount=total_amount,
            status='pending',
            shipping_address=customer.locality,
            shipping_city=customer.city,
            shipping_zipcode=str(customer.zipcode),
            shipping_division=customer.division,
            notes=notes,
        )
        for ci in cart_items:
            OrderItem.objects.create(
                order=order,
                product=ci.product,
                quantity=ci.quantity,
                price=ci.product.discounted_price,
            )

        # ---- Cash on Delivery ---------------------------------------------
        if payment_method == 'cash_on_delivery':
            Payment.objects.create(
                order=order,
                amount=total_amount,
                payment_method='cash_on_delivery',
                payment_status='pending',
            )
            order.status = 'confirmed'
            order.save()
            cart_items.delete()
            messages.success(request, "Order placed successfully with Cash on Delivery.")
            return redirect('orders')

        # ---- Online: Stripe (test mode) ------------------------------------
        if payment_method == 'stripe':
            from .stripe_utils import create_checkout_session
            result = create_checkout_session(order, request)
            if result.get('success'):
                Payment.objects.create(
                    order=order,
                    amount=total_amount,
                    payment_method='online',
                    payment_status='pending',
                    stripe_checkout_id=result['checkout_id'],
                )
                # Cart is only cleared once payment_success confirms the
                # payment, so a cancelled/failed attempt can be retried.
                return redirect(result['checkout_url'])
            order.delete()
            messages.error(request, f"Payment initialization failed: {result.get('error', 'Unknown error')}")
            return redirect('checkout')

        # ---- Online: SSLCommerz (sandbox) ----------------------------------
        if payment_method == 'sslcommerz':
            from sslcommerz_lib import SSLCOMMERZ
            tran_id = uuid.uuid4().hex[:16].upper()
            payment = Payment.objects.create(
                order=order,
                amount=total_amount,
                payment_method='online',
                payment_status='pending',
                transaction_id=tran_id,
            )
            sslcz = SSLCOMMERZ(settings.SSLCZ)
            post_body = {
                "total_amount": float(total_amount),
                "currency": "BDT",
                "tran_id": tran_id,
                "success_url": request.build_absolute_uri(reverse("payment_success")),
                "fail_url": request.build_absolute_uri(reverse("payment_fail")),
                "cancel_url": request.build_absolute_uri(reverse("payment_cancel")),
                "ipn_url": request.build_absolute_uri(reverse("payment_ipn")),
                "emi_option": 0,
                "cus_name": customer.name or user.get_full_name() or user.username,
                "cus_email": user.email or "test@example.com",
                "cus_phone": str(customer.mobile) or "01700000000",
                "cus_add1": customer.locality or "Dhaka",
                "cus_city": customer.city or "Dhaka",
                "cus_postcode": str(customer.zipcode) or "1212",
                "cus_country": "Bangladesh",
                "shipping_method": "NO",
                "num_of_item": cart_items.count(),
                "product_name": "Aamal Food Order",
                "product_category": "Ecommerce",
                "product_profile": "general",
            }
            response = sslcz.createSession(post_body)
            if response.get("status") == "SUCCESS" and response.get("GatewayPageURL"):
                return redirect(response["GatewayPageURL"])
            order.delete()
            payment.delete()
            messages.error(request, f"Payment initialization failed: {response.get('failedreason', 'Unknown error')}")
            return redirect('checkout')

        order.delete()
        messages.error(request, "Please choose a valid payment method.")
        return redirect('checkout')

@login_required
def orders(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    
    # A user can have more than one Customer (address) record, so fetch orders
    # across all of them instead of Customer.objects.get(), which raises
    # MultipleObjectsReturned when a user has several addresses.
    order_placed = Order.objects.filter(
        customer__user=request.user
    ).order_by('-created_at')
    customer = Customer.objects.filter(user=request.user).first()

    return render(request, 'app/orders.html', locals())

@login_required
def plus_cart(request):
    if request.method == 'GET':
        prod_id = request.GET['prod_id']
        c = Cart.objects.filter(user=request.user, product_id=prod_id).first()
        if c:
            c.quantity += 1
            c.save()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discounted_price
            amount += value
        totalamount = amount + 40
        data = {
            'quantity': c.quantity if c else 0,
            'amount': amount,
            'totalamount': totalamount
        }
        return JsonResponse(data)
    
@login_required
def minus_cart(request):
    if request.method == 'GET':
        prod_id = request.GET['prod_id']
        c = Cart.objects.filter(user=request.user, product_id=prod_id).first()
        if c and c.quantity > 1:
            c.quantity -= 1
            c.save()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discounted_price
            amount += value
        totalamount = amount + 40
        data = {
            'quantity': c.quantity if c else 0,
            'amount': amount,
            'totalamount': totalamount
        }
        return JsonResponse(data)

@login_required    
def remove_cart(request):
    if request.method == 'GET':
        prod_id = request.GET['prod_id']
        c = Cart.objects.filter(user=request.user, product_id=prod_id).first()
        if c:
            c.delete()
        user = request.user
        cart = Cart.objects.filter(user=user)
        amount = 0
        for p in cart:
            value = p.quantity * p.product.discounted_price
            amount += value
        totalamount = amount + 40
        data = {
            'amount': amount,
            'totalamount': totalamount
        }
        return JsonResponse(data)

@login_required
def show_wishlist(request):
    user = request.user
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    product = Wishlist.objects.filter(user=user)
    return render(request, 'app/wishlist.html', locals())

@login_required    
def plus_wishlist(request):
    if request.method == 'GET':
        prod_id = request.GET['prod_id']
        product = Product.objects.get(id=prod_id)
        wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
        if created:
            message = "Product added to wishlist."
        else:
            message = "Product is already in wishlist."
        data = {
            'message': message
        }
        return JsonResponse(data)

@login_required
def minus_wishlist(request):
    if request.method == 'GET':
        prod_id = request.GET['prod_id']
        wishlist_item = Wishlist.objects.filter(user=request.user, product_id=prod_id).first()
        if wishlist_item:
            wishlist_item.delete()
            message = "Product removed from wishlist."
        else:
            message = "Product not found in wishlist."
        data = {
            'message': message
        }
        return JsonResponse(data)

@login_required
def search(request):
    query = request.GET.get('search') or ''
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    # Guard against a missing query so title__icontains never receives None.
    if query.strip():
        product = Product.objects.filter(Q(title__icontains=query))
    else:
        product = Product.objects.none()
    return render(request, 'app/search.html', locals())