from django.db.models import Count
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from .models import Product, Customer, Cart, Order, OrderItem, Payment, Wishlist
from .forms import CustomerProfileForm, CustomerRegistrationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator



#testing payment gateway


from decimal import Decimal
import uuid
import requests

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

from sslcommerz_lib import SSLCOMMERZ

@login_required
def initiate_payment(request):
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request")

    total_str = request.POST.get("totamount") or "0"
    try:
        total = Decimal(total_str)
    except Exception:
        total = Decimal("0.00")

    if total <= 0:
        messages.error(request, "Amount must be greater than 0.")
        return redirect("checkout")

    sslcz = SSLCOMMERZ(settings.SSLCZ)

    # Generate unique transaction ID
    tran_id = uuid.uuid4().hex[:12].upper()

    # Save payment as Pending
    Payment.objects.create(
        user=request.user,
        transaction_id=tran_id,
        amount=total,
        status="Pending"
    )

    # Callback URLs
    success_url = request.build_absolute_uri(reverse("payment_success"))
    fail_url    = request.build_absolute_uri(reverse("payment_fail"))
    cancel_url  = request.build_absolute_uri(reverse("payment_cancel"))
    ipn_url     = request.build_absolute_uri(reverse("payment_ipn"))

    post_body = {
        "total_amount": float(total),
        "currency": "BDT",
        "tran_id": tran_id,
        "success_url": success_url,
        "fail_url": fail_url,
        "cancel_url": cancel_url,
        "ipn_url": ipn_url,
        "emi_option": 0,
        "cus_name": request.user.get_full_name() or request.user.username,
        "cus_email": request.user.email or "test@example.com",
        "cus_phone": "01700000000",
        "cus_add1": "Dhaka",
        "cus_city": "Dhaka",
        "cus_postcode": "1212",
        "cus_country": "Bangladesh",
        "shipping_method": "NO",
        "num_of_item": 1,
        "product_name": "Cart Checkout",
        "product_category": "Ecommerce",
        "product_profile": "general",
    }

    response = sslcz.createSession(post_body)
    if response.get("status") == "SUCCESS" and response.get("GatewayPageURL"):
        return redirect(response["GatewayPageURL"])

    messages.error(request, "Payment initialization failed.")
    return redirect("checkout")


@csrf_exempt
def payment_success(request):
    # Check for Stripe parameters
    session_id = request.GET.get("session_id")
    order_id = request.GET.get("order_id")
    
    # Check for SSLCOMMERZ parameters
    val_id = request.GET.get("val_id")
    tran_id = request.GET.get("tran_id")

    # Handle Stripe payments
    if session_id and order_id:
        try:
            from .stripe_utils import verify_checkout_session
            verify_result = verify_checkout_session(session_id)
            
            if not verify_result['success']:
                messages.error(request, f"Payment verification failed: {verify_result.get('error', 'Unknown error')}")
                return redirect("checkout")
            
            # Get the order
            order = Order.objects.get(id=order_id)
            
            # Update payment status
            payment = Payment.objects.filter(stripe_checkout_id=session_id).first()
            if payment:
                payment.payment_status = 'verified'
                payment.stripe_payment_intent_id = verify_result.get('payment_intent_id')
                payment.save()
                
                # Update order status
                order.status = 'confirmed'
                order.payment_status = 'verified'
                order.save()
                
                messages.success(request, "Payment successful! Your order has been confirmed.")
                return redirect("orders")
            else:
                messages.error(request, "Payment record not found.")
                return redirect("checkout")
                
        except Exception as e:
            messages.error(request, f"Error processing payment: {str(e)}")
            return redirect("checkout")
    
    # Handle SSLCOMMERZ payments
    elif val_id and tran_id:
        # Call SSLCOMMERZ Validation API
        params = {
            "val_id": val_id,
            "store_id": settings.SSLCZ["store_id"],
            "store_passwd": settings.SSLCZ["store_pass"],
            "format": "json"
        }
        validation_url = "https://sandbox.sslcommerz.com/validator/api/validationserverAPI.php"

        try:
            response = requests.get(validation_url, params=params)
            result = response.json()
        except Exception as e:
            messages.error(request, f"Payment validation failed: {str(e)}")
            return redirect("checkout")

        # Verify if payment is VALID
        if result.get("status") != "VALID":
            messages.error(request, "Payment could not be validated.")
            return redirect("checkout")

        # Update Payment record
        payment = Payment.objects.filter(transaction_id=tran_id).first()
        if payment:
            payment.status = "Completed"
            payment.val_id = val_id
            payment.save()
    else:
        messages.error(request, "Invalid payment response.")
        return redirect("checkout")

    # For SSLCOMMERZ, create orders from cart
    if val_id and tran_id:
        cart = request.session.get("cart", {})
        if not cart:
            messages.error(request, "Cart empty, cannot create order.")
            return redirect("cart")

        # Get customer
        try:
            customer = Customer.objects.get(user=request.user)
        except Customer.DoesNotExist:
            messages.error(request, "Customer profile not found. Please update your profile.")
            return redirect("profile")
            
        # Calculate total amount
        total_amount = 0
        for product_id, qty in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                total_amount += product.discounted_price * qty
            except Product.DoesNotExist:
                continue
                
        # Create Order
        order = Order.objects.create(
            customer=customer,
            total_amount=total_amount,
            status="confirmed",
            payment_status="verified",
            shipping_address=customer.locality,
            shipping_city=customer.city,
            shipping_zipcode=str(customer.zipcode),
            shipping_division=customer.division
        )
        
        # Create Order Items
        for product_id, qty in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=product.discounted_price
                )
            except Product.DoesNotExist:
                continue
                
        # Link payment to order
        if payment:
            payment.order = order
            payment.save()
            
        # Clear cart
        request.session['cart'] = {}
        
        messages.success(request, "Order placed successfully!")
        return redirect("orders")
        
        # End of SSLCOMMERZ payment processing

@csrf_exempt
def payment_ipn(request):
    # This endpoint is called by SSLCOMMERZ after payment
    # You can log the data or validate it here if needed
    if request.method == "POST":
        # You can print or log the posted data for debugging
        print(request.POST)
    return HttpResponse("IPN received")

@csrf_exempt
def payment_fail(request):
    tran_id = request.GET.get("tran_id")
    payment = Payment.objects.filter(transaction_id=tran_id).first()
    if payment:
        payment.status = "Failed"
        payment.save()
    messages.error(request, "Payment failed. Please try again.")
    return redirect("checkout")


@csrf_exempt
def payment_cancel(request):
    # Check for Stripe parameters
    order_id = request.GET.get("order_id")
    
    # Check for SSLCOMMERZ parameters
    tran_id = request.GET.get("tran_id")
    
    # Handle Stripe payments
    if order_id:
        try:
            # Get the order
            order = Order.objects.get(id=order_id)
            
            # Update order status
            order.status = 'canceled'
            order.save()
            
            # Update payment status if exists
            payment = order.payments.first()
            if payment:
                payment.payment_status = 'failed'
                payment.save()
                
            messages.error(request, "Payment was canceled. You can try again or choose a different payment method.")
            return redirect("checkout")
        except Exception as e:
            messages.error(request, f"Error processing payment cancellation: {str(e)}")
            return redirect("checkout")
    
    # Handle SSLCOMMERZ payments
    elif tran_id:
        payment = Payment.objects.filter(transaction_id=tran_id).first()
        if payment:
            payment.status = "Cancelled"
            payment.save()
        messages.error(request, "Payment cancelled.")
        return redirect("checkout")
    
    # No valid parameters
    else:
        messages.error(request, "Invalid payment cancellation request.")
        return redirect("checkout")










@login_required
def home(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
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
        title = Product.objects.filter(category=product[0].category).values('title')
        return render(request, 'app/category.html', locals())

@method_decorator(login_required, name='dispatch')
class ProductDetail(View):
    def get(self,request, pk):
        product = Product.objects.get(pk=pk)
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
    product = Product.objects.get(id=product_id)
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

@method_decorator(login_required, name='dispatch')
class checkout(View):
    def get(self, request):
        totalitem = 0
        wishitem = 0
        if request.user.is_authenticated:
            totalitem = len(Cart.objects.filter(user=request.user))
            wishitem = len(Wishlist.objects.filter(user=request.user))
        user = request.user
        add = Customer.objects.filter(user=user)
        cart_items = Cart.objects.filter(user=user)
        amount = 0
        for p in cart_items:
            value = p.quantity * p.product.discounted_price
            amount += value
        totalamount = amount + 40  # Assuming a fixed shipping cost of 40
        
        # Add Stripe publishable key for the checkout template
        from django.conf import settings
        stripe_publishable_key = settings.STRIPE_PUBLISHABLE_KEY
        
        return render(request, 'app/checkout.html', locals())

@login_required
def orders(request):
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    
    # Get customer for the current user
    try:
        customer = Customer.objects.get(user=request.user)
        # Get orders for the customer
        order_placed = Order.objects.filter(customer=customer).order_by('-created_at')
    except Customer.DoesNotExist:
        order_placed = []
    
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
    query = request.GET.get('search')
    totalitem = 0
    wishitem = 0
    if request.user.is_authenticated:
        totalitem = len(Cart.objects.filter(user=request.user))
        wishitem = len(Wishlist.objects.filter(user=request.user))
    product = Product.objects.filter(Q(title__icontains=query))
    return render(request, 'app/search.html', locals())