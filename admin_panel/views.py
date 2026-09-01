from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.db.models import Q, Sum, Count, F, ExpressionWrapper, fields, Case, When, Value, IntegerField, DecimalField
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.models import User
from django.utils import timezone
from django.views.decorators.http import require_POST
import csv
from datetime import datetime, timedelta
from .decorators import admin_required

from app1.models import Product, Customer, Order, OrderItem, Payment, Cart
from .models import (
    Staff, SalaryPayment, Inventory, InventoryLog,
    DeliveryAssignment, PaymentVerification, PaymentHistory, Refund, PaymentReminder
)

# Helper function to check if user is staff or admin
def is_admin_or_staff(user):
    # Check if user is authenticated
    if not user.is_authenticated:
        return False

    # Check if user is staff, superuser, or has a staff profile
    return user.is_staff or user.is_superuser or hasattr(user, 'staff_profile')


class AdminLoginView(LoginView):
    """LoginView with redirect_authenticated_user, but staff-aware.

    Plain LoginView's redirect_authenticated_user only checks is_authenticated,
    not staff status. If a non-staff account ends up attached to the admin
    session cookie, that shortcut sends them straight back to the dashboard,
    which rejects them and sends them back here — an infinite redirect loop.
    Log out any non-staff session first so the login form can render instead.
    """
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not is_admin_or_staff(request.user):
            auth_logout(request)
        return super().dispatch(request, *args, **kwargs)

# Dashboard
@admin_required
def dashboard(request):
    # Get counts for dashboard stats
    total_products = Product.objects.count()
    total_customers = Customer.objects.count()
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    
    # Get low stock items
    low_stock_items = Inventory.objects.filter(quantity__lte=F('low_stock_threshold'))
    
    # Recent orders
    recent_orders = Order.objects.order_by('-created_at')[:10]
    
    # Sales data for chart - last 7 days
    today = datetime.now().date()
    last_week = today - timedelta(days=7)
    
    daily_sales = Order.objects.filter(
        created_at__gte=last_week
    ).extra(
        select={'day': 'date(created_at)'}
    ).values('day').annotate(
        total=Sum('total_amount')
    ).order_by('day')
    
    # Top selling products data
    top_products = OrderItem.objects.values(
        'product__title'
    ).annotate(
        total_quantity=Sum('quantity')
    ).order_by('-total_quantity')[:5]
    
    context = {
        'total_products': total_products,
        'total_customers': total_customers,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'low_stock_items': low_stock_items,
        'recent_orders': recent_orders,
        'daily_sales': daily_sales,
        'top_products': top_products,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)

# Inventory Management Views
@admin_required
def inventory_list(request):
    # Start with all inventory items
    inventories = Inventory.objects.all()
    
    # Search by product name
    search_query = request.GET.get('search', '')
    if search_query:
        inventories = inventories.filter(product__title__icontains=search_query)
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        inventories = inventories.filter(product__category=category_filter)
    
    # Filter by stock status
    stock_filter = request.GET.get('stock', '')
    if stock_filter == 'low':
        inventories = inventories.filter(quantity__lte=F('low_stock_threshold'))
    elif stock_filter == 'out':
        inventories = inventories.filter(quantity=0)
    elif stock_filter == 'expiring':
        # Items expiring within 30 days
        thirty_days_later = timezone.now().date() + timedelta(days=30)
        inventories = inventories.filter(expiry_date__lte=thirty_days_later, expiry_date__gte=timezone.now().date())
    
    # Get all product categories for the filter dropdown
    from app1.models import CATEGORY_CHOICES
    categories = CATEGORY_CHOICES
    
    # Define expiring_soon_date for template
    expiring_soon_date = timezone.now().date() + timedelta(days=30)
    
    return render(request, 'admin_panel/inventory/list.html', {
        'inventory_items': inventories,
        'categories': categories,
        'expiring_soon_date': expiring_soon_date
    })

@admin_required
def add_inventory(request):
    if request.method == 'POST':
        product_id = request.POST.get('product')
        quantity = request.POST.get('quantity')
        low_stock_threshold = request.POST.get('low_stock_threshold')
        expiry_date = request.POST.get('expiry_date')
        supplier = request.POST.get('supplier')
        supplier_contact = request.POST.get('supplier_contact')
        
        product = get_object_or_404(Product, id=product_id)
        
        # Check if inventory already exists for this product
        inventory, created = Inventory.objects.get_or_create(
            product=product,
            defaults={
                'quantity': quantity,
                'low_stock_threshold': low_stock_threshold,
                'expiry_date': expiry_date or None,
                'supplier': supplier,
                'supplier_contact': supplier_contact
            }
        )
        
        if not created:
            # Update existing inventory
            inventory.quantity = quantity
            inventory.low_stock_threshold = low_stock_threshold
            inventory.expiry_date = expiry_date or None
            inventory.supplier = supplier
            inventory.supplier_contact = supplier_contact
            inventory.save()
        
        # Create inventory log
        InventoryLog.objects.create(
            inventory=inventory,
            action='add' if created else 'adjust',
            quantity=quantity,
            performed_by=request.user,
            notes=f"{'Added' if created else 'Updated'} inventory for {product.title}"
        )
        
        messages.success(request, f"Inventory for {product.title} has been {'added' if created else 'updated'} successfully.")
        return redirect('admin_panel:inventory_list')
    
    # Get products that don't have inventory yet
    products = Product.objects.all()
    return render(request, 'admin_panel/inventory/add.html', {'products': products})

@admin_required
def update_inventory(request, pk):
    inventory = get_object_or_404(Inventory, pk=pk)
    
    if request.method == 'POST':
        old_quantity = inventory.quantity
        new_quantity = int(request.POST.get('quantity'))
        inventory.quantity = new_quantity
        inventory.low_stock_threshold = request.POST.get('low_stock_threshold')
        inventory.expiry_date = request.POST.get('expiry_date') or None
        inventory.supplier = request.POST.get('supplier')
        inventory.supplier_contact = request.POST.get('supplier_contact')
        inventory.save()
        
        # Create inventory log for the change
        quantity_change = new_quantity - old_quantity
        action = 'add' if quantity_change > 0 else 'remove' if quantity_change < 0 else 'adjust'
        
        InventoryLog.objects.create(
            inventory=inventory,
            action=action,
            quantity=abs(quantity_change) if action != 'adjust' else 0,
            performed_by=request.user,
            notes=f"Updated inventory for {inventory.product.title}"
        )
        
        messages.success(request, f"Inventory for {inventory.product.title} has been updated successfully.")
        return redirect('admin_panel:inventory_list')
    
    return render(request, 'admin_panel/inventory/update.html', {'inventory': inventory})

@admin_required
def delete_inventory(request, pk):
    inventory = get_object_or_404(Inventory, pk=pk)
    product_title = inventory.product.title
    
    if request.method == 'POST':
        # Create a log before deleting
        InventoryLog.objects.create(
            inventory=inventory,
            action='remove',
            quantity=inventory.quantity,
            performed_by=request.user,
            notes=f"Deleted inventory for {product_title}"
        )
        
        inventory.delete()
        messages.success(request, f"Inventory for {product_title} has been deleted successfully.")
        return redirect('admin_panel:inventory_list')
    
    return render(request, 'admin_panel/inventory/delete.html', {'inventory': inventory})

@admin_required
def inventory_logs(request):
    logs = InventoryLog.objects.all().order_by('-timestamp')
    return render(request, 'admin_panel/inventory/logs.html', {'logs': logs})

@admin_required
def inventory_log(request, pk):
    inventory_item = get_object_or_404(Inventory, pk=pk)
    inventory_logs = InventoryLog.objects.filter(inventory=inventory_item).order_by('-timestamp')
    
    # For expiring soon badge
    expiring_soon_date = timezone.now().date() + timezone.timedelta(days=30)
    
    return render(request, 'admin_panel/inventory/log.html', {
        'inventory_item': inventory_item,
        'inventory_logs': inventory_logs,
        'expiring_soon_date': expiring_soon_date
    })

@admin_required
def inventory_update_stock(request, pk):
    inventory_item = get_object_or_404(Inventory, pk=pk)
    
    if request.method == 'POST':
        quantity_change = int(request.POST.get('quantity_change', 0))
        notes = request.POST.get('notes', '')
        
        if quantity_change != 0:
            # Update inventory quantity
            inventory_item.quantity += quantity_change
            inventory_item.save()
            
            # Create log entry
            action = 'add' if quantity_change > 0 else 'remove'
            InventoryLog.objects.create(
                inventory=inventory_item,
                action=action,
                quantity=abs(quantity_change),
                performed_by=request.user,
                notes=notes
            )
            
            messages.success(request, f'Stock updated successfully. New quantity: {inventory_item.quantity}')
        else:
            messages.warning(request, 'No quantity change specified.')
    
    return redirect('admin_panel:inventory_log', pk=inventory_item.pk)

# Staff Management Views
@admin_required
def staff_list(request):
    # Import Staff at the beginning of the function
    from .models import Staff
    
    # Start with all staff members
    staff_members = Staff.objects.all()
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        staff_members = staff_members.filter(
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(contact__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Filter by role
    role_filter = request.GET.get('role', '')
    if role_filter:
        staff_members = staff_members.filter(role=role_filter)
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        staff_members = staff_members.filter(is_active=True)
    elif status_filter == 'inactive':
        staff_members = staff_members.filter(is_active=False)
    
    # Get all roles for the filter dropdown
    from .models import ROLE_CHOICES
    roles = ROLE_CHOICES
    
    return render(request, 'admin_panel/staff/list.html', {
        'staff_members': staff_members,
        'roles': roles
    })

@admin_required
def add_staff(request):
    if request.method == 'POST':
        # Get form data
        name = request.POST.get('name')
        employee_id = request.POST.get('employee_id')
        role = request.POST.get('role')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        contact = request.POST.get('contact')
        address = request.POST.get('address')
        salary = request.POST.get('salary')
        payment_date = request.POST.get('payment_date', 1)
        notes = request.POST.get('notes')
        is_active = request.POST.get('is_active') == 'on'
        
        # User account details
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, f"Username '{username}' is already taken. Please choose another.")
            # Get all roles for the form dropdown
            from .models import ROLE_CHOICES
            roles = ROLE_CHOICES
            return render(request, 'admin_panel/staff/add.html', {'roles': roles})
        
        # Create user account
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name.split()[0] if ' ' in name else name,
            last_name=' '.join(name.split()[1:]) if ' ' in name else ''
        )
        
        # Set staff status based on role
        if role == 'admin':
            user.is_staff = True
            user.save()
        
        # Create staff profile
        staff = Staff.objects.create(
            user=user,
            name=name,
            employee_id=employee_id,
            role=role,
            email=email,
            phone=phone,
            contact=contact,
            address=address,
            salary=salary,
            payment_date=payment_date,
            notes=notes,
            is_active=is_active
        )
        
        # Handle photo upload if provided
        if 'photo' in request.FILES:
            staff.photo = request.FILES['photo']
            staff.save()
        
        messages.success(request, f"{name} has been added as {staff.get_role_display()} successfully.")
        return redirect('admin_panel:staff_list')
    
    # Get all roles for the form dropdown
    from .models import ROLE_CHOICES
    roles = ROLE_CHOICES
    return render(request, 'admin_panel/staff/add.html', {'roles': roles})

@admin_required
def update_staff(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    user = staff.user
    
    if request.method == 'POST':
        # Get form data
        name = request.POST.get('name')
        employee_id = request.POST.get('employee_id')
        role = request.POST.get('role')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        contact = request.POST.get('contact')
        address = request.POST.get('address')
        salary = request.POST.get('salary')
        payment_date = request.POST.get('payment_date', 1)
        notes = request.POST.get('notes')
        is_active = request.POST.get('is_active') == 'on'
        
        # Update user information
        user.email = email
        user.first_name = name.split()[0] if ' ' in name else name
        user.last_name = ' '.join(name.split()[1:]) if ' ' in name else ''
        
        # Update password if provided
        new_password = request.POST.get('password')
        if new_password:
            user.set_password(new_password)
        
        # Set staff status based on role
        if role == 'admin':
            user.is_staff = True
        else:
            user.is_staff = False
        
        user.save()
        
        # Update staff profile
        staff.name = name
        staff.employee_id = employee_id
        staff.role = role
        staff.email = email
        staff.phone = phone
        staff.contact = contact
        staff.address = address
        staff.salary = salary
        staff.payment_date = payment_date
        staff.notes = notes
        staff.is_active = is_active
        
        # Handle photo upload if provided
        if 'photo' in request.FILES:
            staff.photo = request.FILES['photo']
        
        staff.save()
        
        messages.success(request, f"{name}'s information has been updated successfully.")
        return redirect('admin_panel:staff_detail', pk=staff.pk)
    
    # Get all roles for the form dropdown
    from .models import ROLE_CHOICES
    roles = ROLE_CHOICES
    return render(request, 'admin_panel/staff/update.html', {'staff': staff, 'roles': roles})

@admin_required
def delete_staff(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    if request.method == 'POST':
        # Deactivate staff instead of deleting
        staff.is_active = False
        staff.save()
        messages.success(request, f"{staff.name} has been deactivated.")
        return redirect('admin_panel:staff_list')
    return render(request, 'admin_panel/staff/delete.html', {'staff': staff})

@admin_required
def staff_detail(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    salary_payments = SalaryPayment.objects.filter(staff=staff).order_by('-payment_date')
    return render(request, 'admin_panel/staff/detail.html', {
        'staff': staff,
        'salary_payments': salary_payments
    })

@admin_required
def staff_deactivate(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    staff.is_active = False
    staff.save()
    messages.success(request, f"{staff.name} has been deactivated.")
    return redirect('admin_panel:staff_list')

@admin_required
def salary_payment(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    if request.method == 'POST':
        # Process salary payment form
        amount = request.POST.get('amount')
        payment_date = request.POST.get('payment_date')
        payment_method = request.POST.get('payment_method')
        reference_number = request.POST.get('reference_number')
        notes = request.POST.get('notes')
        
        # Create salary payment record
        SalaryPayment.objects.create(
            staff=staff,
            amount=amount,
            payment_date=payment_date,
            payment_method=payment_method,
            reference_number=reference_number,
            notes=notes
        )
        
        messages.success(request, f"Salary payment for {staff.name} has been recorded.")
        return redirect('admin_panel:staff_detail', pk=staff.pk)
    
    return render(request, 'admin_panel/staff/salary_payment.html', {'staff': staff})

@admin_required
def salary_management(request):
    staffs = Staff.objects.filter(is_active=True)
    salary_payments = SalaryPayment.objects.all().order_by('-payment_date')
    return render(request, 'admin_panel/staff/salary.html', {
        'staffs': staffs,
        'salary_payments': salary_payments
    })

@admin_required
def pay_salary(request):
    if request.method == 'POST':
        # Process salary payment
        pass
    return redirect('admin_panel:salary_management')

# Customer Management Views
@admin_required
def customer_list(request):
    # Get all customers as base queryset
    customers = Customer.objects.all()
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        # Search in name, user email, or mobile
        customers = customers.filter(
            Q(name__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(mobile__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        customers = customers.filter(is_active=True)
    elif status_filter == 'inactive':
        customers = customers.filter(is_active=False)
    
    # Sorting
    sort_by = request.GET.get('sort', 'recent')
    if sort_by == 'recent':
        customers = customers.order_by('-created_at')
    elif sort_by == 'oldest':
        customers = customers.order_by('created_at')
    elif sort_by == 'name':
        customers = customers.order_by('name')
    elif sort_by == 'orders':
        # This would require annotation with Count, but for simplicity we'll skip for now
        customers = customers.order_by('-created_at')  # Default to recent
    
    return render(request, 'admin_panel/customers/list.html', {'customers': customers})

@admin_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    return render(request, 'admin_panel/customers/detail.html', {
        'customer': customer,
        'orders': orders
    })

@admin_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        # Process form data
        name = request.POST.get('name')
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')
        city = request.POST.get('city')
        division = request.POST.get('division')
        zipcode = request.POST.get('zipcode')
        
        # Update customer
        customer.name = name
        customer.mobile = mobile
        customer.address = address
        customer.city = city
        customer.division = division
        customer.zipcode = zipcode
        customer.save()
        
        messages.success(request, f"{customer.name}'s information has been updated successfully.")
        return redirect('admin_panel:customer_detail', pk=customer.id)
    
    return render(request, 'admin_panel/customers/edit.html', {
        'customer': customer
    })

@admin_required
def customer_create(request):
    from django.contrib.auth.models import User
    
    if request.method == 'POST':
        # Process form data
        name = request.POST.get('name')
        email = request.POST.get('email')
        mobile = int(request.POST.get('mobile', 0))
        address = request.POST.get('address')
        city = request.POST.get('city')
        division = request.POST.get('division')
        zipcode = int(request.POST.get('zipcode', 0))
        
        # Check if user with this email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "A user with this email already exists.")
            return render(request, 'admin_panel/customers/create.html')
        
        # Create user account
        username = email  # Use email as username
        import random
        import string
        # Generate random password
        password = ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(10))
        user = User.objects.create_user(username=username, email=email, password=password)
        
        # Create customer profile
        customer = Customer.objects.create(
            user=user,
            name=name,
            mobile=mobile,
            locality=address,
            city=city,
            division=division,
            zipcode=zipcode,
            is_active=True
        )
        
        messages.success(request, f"Customer {name} has been created successfully.")
        return redirect('admin_panel:customer_detail', pk=customer.id)
    
    return render(request, 'admin_panel/customers/create.html')

@admin_required
def customer_activate(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    customer.is_active = True
    customer.save()
    messages.success(request, f"{customer.name} has been activated successfully.")
    return redirect('admin_panel:customer_detail', pk=customer.id)

@admin_required
def customer_deactivate(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    customer.is_active = False
    customer.save()
    messages.success(request, f"{customer.name} has been deactivated successfully.")
    return redirect('admin_panel:customer_detail', pk=customer.id)

# Order Management Views
@admin_required
def order_list(request):
    # Start with all orders and prefetch delivery relationship
    orders = Order.objects.all().order_by('-created_at').prefetch_related('delivery')
    
    # Filter by order ID
    order_id = request.GET.get('order_id', '')
    if order_id:
        orders = orders.filter(id=order_id)
    
    # Filter by customer name or email
    customer_query = request.GET.get('customer', '')
    if customer_query:
        orders = orders.filter(
            Q(customer__name__icontains=customer_query) |
            Q(customer__user__email__icontains=customer_query)
        )
    
    # Filter by order status
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Filter by payment status
    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        orders = orders.filter(payment_status=payment_status)
    
    # Filter by date range
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if date_from:
        try:
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            orders = orders.filter(created_at__date__gte=date_from)
        except ValueError:
            pass  # Invalid date format, ignore this filter
    
    if date_to:
        try:
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
            # Add one day to include the end date fully
            date_to = date_to + timedelta(days=1)
            orders = orders.filter(created_at__date__lt=date_to)
        except ValueError:
            pass  # Invalid date format, ignore this filter
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(orders, 10)  # Show 10 orders per page
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'admin_panel/orders/list.html', {'orders': page_obj})


@admin_required
def order_edit(request, pk):
    order = get_object_or_404(Order, pk=pk)
    
    if request.method == 'POST':
        # Process the form data
        customer_name = request.POST.get('customer_name')
        customer_email = request.POST.get('customer_email')
        customer_mobile = request.POST.get('customer_mobile')
        shipping_address = request.POST.get('shipping_address')
        
        # Update order information
        order.customer_name = customer_name
        order.customer_email = customer_email
        order.customer_mobile = customer_mobile
        order.shipping_address = shipping_address
        order.save()
        
        messages.success(request, f"Order #{order.id} has been updated successfully.")
        return redirect('admin_panel:order_detail', pk=order.id)
    
    return render(request, 'admin_panel/orders/edit.html', {'order': order})

@admin_required
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason')
        
        # Update order status to canceled
        order.status = 'canceled'
        order.save()
        
        # Create a cancellation record if needed
        # You can add a model for order cancellations if you want to track reasons
        
        # If there's a payment associated with this order, handle refund process
        try:
            payment = Payment.objects.get(order=order)
            # Mark payment for refund if it was verified
            if payment.payment_status == 'verified':
                payment.payment_status = 'pending'
                payment.notes = f"Refund pending due to order cancellation. Reason: {reason}"
                payment.save()
        except Payment.DoesNotExist:
            pass
        
        messages.success(request, f"Order #{order.id} has been cancelled successfully.")
        return redirect('admin_panel:order_list')
    
    return render(request, 'admin_panel/orders/cancel.html', {'order': order})

@admin_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    try:
        delivery = DeliveryAssignment.objects.get(order=order)
    except DeliveryAssignment.DoesNotExist:
        delivery = None
    
    # Get all delivery staff for the assignment modal
    delivery_staff = Staff.objects.filter(role='delivery', is_active=True)
    
    # Get payment and verification information if available
    payment = None
    payment_verification = None
    try:
        # Find the latest payment for this order
        payment = Payment.objects.filter(order=order).latest('created_at')
        try:
            payment_verification = PaymentVerification.objects.get(payment=payment)
        except PaymentVerification.DoesNotExist:
            pass
    except Payment.DoesNotExist:
        pass
    
    # Order has no subtotal/shipping_cost fields — total_amount already
    # includes the fixed Tk. 40 shipping fee applied at checkout.
    shipping_cost = 40
    subtotal = order.total_amount - shipping_cost

    return render(request, 'admin_panel/orders/detail.html', {
        'order': order,
        'delivery': delivery,
        'delivery_staff': delivery_staff,
        'payment': payment,
        'payment_verification': payment_verification,
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
    })

@admin_required
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        status = request.POST.get('status')
        order.status = status
        order.save()
        
        # If status is 'delivered', update the delivery assignment if it exists
        if status == 'delivered':
            try:
                delivery = DeliveryAssignment.objects.get(order=order)
                if not delivery.actual_delivery:
                    delivery.actual_delivery = timezone.now()
                    delivery.save()
            except DeliveryAssignment.DoesNotExist:
                pass
        
        messages.success(request, f"Order #{order.id} status updated to {status}.")
        return redirect('admin_panel:order_detail', pk=order.id)

    return render(request, 'admin_panel/orders/update_status.html', {
        'order': order,
        'status_choices': Order._meta.get_field('status').choices,
    })

@admin_required
def order_invoice(request, pk):
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'admin_panel/orders/invoice.html', {
        'order': order,
    })

@admin_required
def order_update_payment(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        payment_status = request.POST.get('payment_status')
        payment_notes = request.POST.get('payment_notes', '')
        
        # Update order payment status (Order.payment_status only supports
        # pending/verified/failed)
        old_status = order.payment_status
        order.payment_status = payment_status
        order.save()

        # Find the latest payment for this order
        try:
            payment = Payment.objects.filter(order=order).latest('created_at')
        except Payment.DoesNotExist:
            payment = None

        # PaymentHistory uses its own vocabulary (pending/paid/failed/refunded),
        # distinct from Order.payment_status — translate instead of reusing the
        # raw value, which would write an invalid "verified" into this model.
        history_status_map = {'verified': 'paid', 'failed': 'failed', 'pending': 'pending'}
        PaymentHistory.objects.create(
            order=order,
            payment=payment,
            status=history_status_map.get(payment_status, 'pending'),
            changed_by=request.user,
            notes=payment_notes
        )
        
        messages.success(request, f"Order #{order.id} payment status updated from {old_status} to {payment_status}.")
    return redirect('admin_panel:order_detail', pk=order.id)

@admin_required
def order_verify_payment(request, pk):
    order = get_object_or_404(Order, pk=pk)
    
    # Get or create payment verification
    try:
        # Find the latest payment for this order
        payment = Payment.objects.filter(order=order).latest('created_at')
        verification, created = PaymentVerification.objects.get_or_create(payment=payment)
    except Payment.DoesNotExist:
        messages.error(request, f"No payment found for Order #{order.id}.")
        return redirect('admin_panel:order_detail', pk=order.id)
    
    if request.method == 'POST':
        verification_status = request.POST.get('verification_status')
        verification_notes = request.POST.get('verification_notes')
        receipt_image = request.FILES.get('receipt_image')
        
        # Store old payment status before updating
        old_payment_status = order.payment_status
        
        verification.status = verification_status
        verification.notes = verification_notes
        verification.verified_by = request.user
        verification.verification_date = timezone.now()
        
        # Handle receipt image upload
        if receipt_image:
            verification.receipt_image = receipt_image
            
        verification.save()

        # Update order payment status to match verification status. Order.payment_status
        # only supports pending/verified/failed (no "refunded" state), so a refund is
        # recorded as a failed payment on the order itself — the full "refunded" detail
        # still lives on the PaymentVerification/PaymentHistory records.
        order_status_map = {'verified': 'verified', 'failed': 'failed', 'refunded': 'failed'}
        if verification_status in order_status_map:
            order.payment_status = order_status_map[verification_status]
        order.save()

        # PaymentHistory uses its own vocabulary (pending/paid/failed/refunded),
        # distinct from Order.payment_status — map separately instead of reusing
        # order.payment_status, which would write an invalid value like "verified".
        history_status_map = {'verified': 'paid', 'failed': 'failed', 'refunded': 'refunded', 'pending': 'pending'}
        if old_payment_status != order.payment_status:
            PaymentHistory.objects.create(
                order=order,
                payment=payment,
                status=history_status_map.get(verification_status, 'pending'),
                changed_by=request.user,
                notes=f"Status updated via verification: {verification_notes}"
            )
        
        messages.success(request, f"Payment verification for Order #{order.id} updated to {verification_status}.")
    return redirect('admin_panel:order_detail', pk=order.id)

@admin_required
def order_assign_staff(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        staff_id = request.POST.get('staff_id')
        staff = get_object_or_404(Staff, pk=staff_id)
        
        # Set estimated delivery time (2 hours from now by default)
        estimated_delivery = timezone.now() + timezone.timedelta(hours=2)
        
        # Check if delivery assignment already exists
        try:
            delivery = DeliveryAssignment.objects.get(order=order)
            delivery.delivery_staff = staff
            if not delivery.estimated_delivery:
                delivery.estimated_delivery = estimated_delivery
            delivery.save()
        except DeliveryAssignment.DoesNotExist:
            # Create new delivery assignment
            delivery = DeliveryAssignment.objects.create(
                order=order,
                delivery_staff=staff,
                assigned_date=timezone.now(),
                estimated_delivery=estimated_delivery
            )
        
        messages.success(request, f"Order #{order.id} assigned to {staff.name}.")
    return redirect('admin_panel:order_detail', pk=order.id)

@admin_required
def assign_delivery(request):
    if request.method == 'POST':
        order_id = request.POST.get('order')
        staff_id = request.POST.get('staff')
        estimated_delivery = request.POST.get('estimated_delivery')
        
        order = get_object_or_404(Order, id=order_id)
        staff = get_object_or_404(Staff, id=staff_id)
        
        # Check if delivery assignment already exists
        delivery, created = DeliveryAssignment.objects.get_or_create(
            order=order,
            defaults={
                'delivery_staff': staff,
                'estimated_delivery': estimated_delivery,
            }
        )
        
        if not created:
            delivery.delivery_staff = staff
            delivery.estimated_delivery = estimated_delivery
            delivery.save()
        
        messages.success(request, f"Delivery for Order #{order.id} assigned to {staff.name}.")
        return redirect('admin_panel:order_detail', pk=order.id)
    
    # Get orders that need delivery assignment
    orders = Order.objects.filter(status__in=['confirmed', 'preparing'])
    delivery_staff = Staff.objects.filter(role='delivery', is_active=True)
    
    return render(request, 'admin_panel/orders/assign_delivery.html', {
        'orders': orders,
        'delivery_staff': delivery_staff
    })

@admin_required
def order_create(request):
    if request.method == 'POST':
        # Process the form data
        customer_id = request.POST.get('customer')
        customer = get_object_or_404(Customer, id=customer_id)
        
        # Create new order
        # Construct shipping address from customer fields
        shipping_address = f"{customer.locality}, {customer.city}, {customer.division}"
        
        order = Order.objects.create(
            customer=customer,
            status='pending',
            payment_status='pending',
            shipping_address=shipping_address,
            shipping_city=customer.city,
            shipping_zipcode=customer.zipcode,
            shipping_division=customer.division,
            total_amount=0  # Will be updated when items are added
        )
        
        messages.success(request, f"Order #{order.id} has been created successfully.")
        return redirect('admin_panel:order_edit', pk=order.id)
    
    # Get all active customers
    customers = Customer.objects.filter(is_active=True)
    
    return render(request, 'admin_panel/orders/create.html', {
        'customers': customers
    })

# Payment Management Views
@admin_required
def payment_analytics(request):
    try:
        # Get all payments
        payments = Payment.objects.all()
        
        # Calculate summary statistics
        current_month = timezone.now().month
        current_year = timezone.now().year
        
        # Monthly revenue
        monthly_payments = payments.filter(
            created_at__month=current_month,
            created_at__year=current_year,
            payment_status='completed'
        )
        monthly_revenue = monthly_payments.aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Total revenue
        completed_payments = payments.filter(payment_status='completed')
        total_revenue = completed_payments.aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Payment counts by status
        pending_payments_count = payments.filter(payment_status='pending').count()
        failed_payments_count = payments.filter(payment_status='failed').count()
        
        # Recent payments
        recent_payments = payments.order_by('-created_at')[:10]
        
        # Revenue trend data (last 30 days)
        today = timezone.now().date()
        thirty_days_ago = today - timezone.timedelta(days=30)
        
        revenue_data = []
        revenue_dates = []
        
        for i in range(30):
            day = thirty_days_ago + timezone.timedelta(days=i)
            day_revenue = payments.filter(
                created_at__date=day,
                payment_status='completed'
            ).aggregate(Sum('amount'))['amount__sum'] or 0
            
            revenue_data.append(day_revenue)
            revenue_dates.append(day.strftime('%b %d'))
        
        # Payment methods distribution
        payment_methods = {
            'cash': payments.filter(payment_method='cash').count(),
            'credit_card': payments.filter(payment_method='credit_card').count(),
            'bank_transfer': payments.filter(payment_method='bank_transfer').count(),
            'mobile_payment': payments.filter(payment_method='mobile_payment').count()
        }
        payment_methods_data = list(payment_methods.values())
        
        # Payment status distribution
        payment_status = {
            'completed': payments.filter(payment_status='completed').count(),
            'pending': payments.filter(payment_status='pending').count(),
            'failed': payments.filter(payment_status='failed').count(),
            'refunded': payments.filter(payment_status='refunded').count()
        }
        payment_status_data = list(payment_status.values())
        
        context = {
            'monthly_revenue': monthly_revenue,
            'total_revenue': total_revenue,
            'pending_payments_count': pending_payments_count,
            'failed_payments_count': failed_payments_count,
            'recent_payments': recent_payments,
            'revenue_data': revenue_data,
            'revenue_dates': revenue_dates,
            'payment_methods_data': payment_methods_data,
            'payment_status_data': payment_status_data
        }
        
        return render(request, 'admin_panel/payments/analytics.html', context)
    except Exception as e:
        messages.error(request, f"Error loading analytics data: {str(e)}")
        return render(request, 'admin_panel/payments/analytics.html', {
            'error': str(e),
            'monthly_revenue': 0,
            'total_revenue': 0,
            'pending_payments_count': 0,
            'failed_payments_count': 0,
            'recent_payments': [],
            'revenue_data': [],
            'revenue_dates': [],
            'payment_methods_data': [0, 0, 0, 0],
            'payment_status_data': [0, 0, 0, 0]
        })

@admin_required
def payment_analytics_data(request):
    """API endpoint for fetching analytics data in JSON format"""
    try:
        time_range = request.GET.get('time_range', 'month')
        
        # Get all payments
        payments = Payment.objects.all()
        
        # Calculate summary statistics
        current_month = timezone.now().month
        current_year = timezone.now().year
        
        # Monthly revenue
        monthly_payments = payments.filter(
            created_at__month=current_month,
            created_at__year=current_year,
            payment_status='completed'
        )
        monthly_revenue = monthly_payments.aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Total revenue
        completed_payments = payments.filter(payment_status='completed')
        total_revenue = completed_payments.aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Payment counts by status
        pending_payments_count = payments.filter(payment_status='pending').count()
        failed_payments_count = payments.filter(payment_status='failed').count()
        
        # Recent payments
        recent_payments = [{
            'id': payment.id,
            'date': payment.created_at.strftime('%b %d, %Y'),
            'amount': float(payment.amount),
            'method': payment.payment_method,
            'status': payment.payment_status
        } for payment in payments.order_by('-created_at')[:10]]
        
        # Revenue trend data
        today = timezone.now().date()
        
        if time_range == 'week':
            days_back = 7
            date_format = '%a'
        elif time_range == 'month':
            days_back = 30
            date_format = '%b %d'
        elif time_range == 'year':
            days_back = 365
            date_format = '%b'
            # For year, we'll group by month instead of day
            revenue_data = []
            revenue_dates = []
            
            for i in range(12):
                month = (timezone.now().month - i) % 12 or 12
                year = timezone.now().year - ((timezone.now().month - i) // 12)
                month_revenue = payments.filter(
                    created_at__month=month,
                    created_at__year=year,
                    payment_status='completed'
                ).aggregate(Sum('amount'))['amount__sum'] or 0
                
                revenue_data.append(month_revenue)
                revenue_dates.append(datetime(year, month, 1).strftime('%b'))
            
            # Reverse the lists to get chronological order
            revenue_data.reverse()
            revenue_dates.reverse()
        else:
            days_back = 30  # Default to month
            date_format = '%b %d'
        
        # Only calculate daily data if not yearly view
        if time_range != 'year':
            days_ago = today - timezone.timedelta(days=days_back)
            
            revenue_data = []
            revenue_dates = []
            
            for i in range(days_back):
                day = days_ago + timezone.timedelta(days=i)
                day_revenue = payments.filter(
                    created_at__date=day,
                    payment_status='completed'
                ).aggregate(Sum('amount'))['amount__sum'] or 0
                
                revenue_data.append(day_revenue)
                revenue_dates.append(day.strftime(date_format))
        
        # Payment methods distribution
        payment_methods = {
            'cash': payments.filter(payment_method='cash').count(),
            'credit_card': payments.filter(payment_method='credit_card').count(),
            'bank_transfer': payments.filter(payment_method='bank_transfer').count(),
            'mobile_payment': payments.filter(payment_method='mobile_payment').count()
        }
        
        # Payment status distribution
        payment_status = {
            'completed': payments.filter(payment_status='completed').count(),
            'pending': payments.filter(payment_status='pending').count(),
            'failed': payments.filter(payment_status='failed').count(),
            'refunded': payments.filter(payment_status='refunded').count()
        }
        
        data = {
            'success': True,
            'monthly_revenue': float(monthly_revenue),
            'total_revenue': float(total_revenue),
            'pending_payments_count': pending_payments_count,
            'failed_payments_count': failed_payments_count,
            'recent_payments': recent_payments,
            'revenue_data': [float(x) for x in revenue_data],
            'revenue_dates': revenue_dates,
            'payment_methods': payment_methods,
            'payment_status': payment_status
        }
        
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@admin_required
def payment_detail(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    # Get verification information if available
    try:
        verification = PaymentVerification.objects.get(payment=payment)
    except PaymentVerification.DoesNotExist:
        verification = None
    
    # Get refund information if available
    refunds = Refund.objects.filter(payment=payment)
    
    # Get order information if available
    order = None
    if payment.order:
        order = payment.order
    
    return render(request, 'admin_panel/payments/detail.html', {
        'payment': payment,
        'verification': verification,
        'refunds': refunds,
        'order': order
    })

@admin_required
def payment_edit(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    if request.method == 'POST':
        # Process the form data
        payment.payment_method = request.POST.get('payment_method')
        payment.transaction_id = request.POST.get('transaction_id')
        payment.notes = request.POST.get('notes')
        
        # Only update status if it's changed and user has permission
        new_status = request.POST.get('payment_status')
        if new_status and new_status != payment.payment_status:
            payment.payment_status = new_status
            
        payment.save()
        messages.success(request, f'Payment #{payment.id} has been updated successfully.')
        return redirect('admin_panel:payment_detail', pk=payment.id)
    
    return render(request, 'admin_panel/payments/edit.html', {
        'payment': payment
    })

@admin_required
def payment_list(request):
    # Start with all payments
    payments = Payment.objects.all().order_by('-created_at')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        payments = payments.filter(
            Q(transaction_id__icontains=search_query) |
            Q(stripe_checkout_id__icontains=search_query) |
            Q(stripe_payment_intent_id__icontains=search_query) |
            Q(order__id__icontains=search_query)
        )
    
    # Filter by payment method
    payment_method = request.GET.get('payment_method', '')
    if payment_method:
        payments = payments.filter(payment_method=payment_method)
    
    # Filter by payment status
    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        payments = payments.filter(payment_status=payment_status)
    
    # Filter by date range
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if date_from:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        payments = payments.filter(created_at__date__gte=date_from)
    
    if date_to:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        # Add one day to include the end date fully
        date_to = date_to + timedelta(days=1)
        payments = payments.filter(created_at__date__lt=date_to)
    
    # Filter by amount range
    amount_min = request.GET.get('amount_min', '')
    amount_max = request.GET.get('amount_max', '')
    
    if amount_min:
        payments = payments.filter(amount__gte=float(amount_min))
    
    if amount_max:
        payments = payments.filter(amount__lte=float(amount_max))
    
    # Filter by payment type
    payment_type = request.GET.get('payment_type', '')
    if payment_type == 'order':
        payments = payments.filter(order__isnull=False)
    elif payment_type == 'refund':
        # Assuming refunds have a specific field or status
        payments = payments.filter(payment_status='refunded')
    
    # Calculate summary statistics for the dashboard
    total_payments_month = payments.filter(
        created_at__month=timezone.now().month,
        created_at__year=timezone.now().year
    ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Calculate payment statistics by status
    completed_payments = payments.filter(payment_status='verified').aggregate(Sum('amount'))['amount__sum'] or 0
    pending_payments = payments.filter(payment_status='pending').aggregate(Sum('amount'))['amount__sum'] or 0
    refunded_payments = payments.filter(Q(payment_status='failed')).aggregate(Sum('amount'))['amount__sum'] or 0
    
    return render(request, 'admin_panel/payments/list.html', {
        'payments': payments,
        'total_payments_month': total_payments_month,
        'completed_payments': completed_payments,
        'pending_payments': pending_payments,
        'refunded_payments': refunded_payments
    })

@admin_required
def verify_payment(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    if request.method == 'POST':
        transaction_id = request.POST.get('transaction_id')
        notes = request.POST.get('verification_notes')
        
        # Update payment transaction ID if provided
        if transaction_id:
            payment.transaction_id = transaction_id
            payment.save()
        
        verification, created = PaymentVerification.objects.get_or_create(
            payment=payment,
            defaults={
                'status': 'verified',
                'verified_by': request.user,
                'verification_date': datetime.now(),
                'notes': notes
            }
        )
        
        if not created:
            verification.status = 'verified'
            verification.verified_by = request.user
            verification.verification_date = datetime.now()
            verification.notes = notes
            verification.save()
        
        # Update payment status to completed
        payment.payment_status = 'completed'
        payment.save()
        
        messages.success(request, f"Payment #{payment.id} has been verified successfully.")
        return redirect('admin_panel:payment_list')
    
    try:
        verification = PaymentVerification.objects.get(payment=payment)
    except PaymentVerification.DoesNotExist:
        verification = None
    
    # Get order information if available
    order = None
    if payment.order:
        order = payment.order
    
    return render(request, 'admin_panel/payments/verify.html', {
        'payment': payment,
        'verification': verification,
        'order': order
    })

@admin_required
def generate_receipt(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    # Get verification information if available
    try:
        verification = PaymentVerification.objects.get(payment=payment)
    except PaymentVerification.DoesNotExist:
        verification = None
        
    # Get order information if available
    order = None
    if payment.order:
        order = payment.order
    
    return render(request, 'admin_panel/payments/receipt.html', {
        'payment': payment,
        'verification': verification,
        'order': order
    })

@admin_required
def process_refund(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    if request.method == 'POST':
        amount = request.POST.get('refund_amount')
        reason = request.POST.get('refund_reason')
        notes = request.POST.get('refund_notes')
        
        refund = Refund.objects.create(
            payment=payment,
            amount=amount,
            reason=reason,
            processed_by=request.user,
            reference_number=notes
        )
        
        # Update payment verification status if it exists
        try:
            verification = PaymentVerification.objects.get(payment=payment)
            verification.status = 'refunded'
            verification.save()
        except PaymentVerification.DoesNotExist:
            pass
        
        messages.success(request, f"Refund processed for Payment #{payment.id}.")
        return redirect('admin_panel:payment_list')
    
    return render(request, 'admin_panel/payments/refund.html', {'payment': payment})

@admin_required
def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    
    # Get order information if available
    order = None
    if payment.order:
        order = payment.order
    
    if request.method == 'POST':
        payment_id = payment.id
        payment.delete()
        messages.success(request, f"Payment #{payment_id} has been deleted successfully.")
        return redirect('admin_panel:payment_list')
    
    return render(request, 'admin_panel/payments/delete.html', {
        'payment': payment,
        'order': order
    })

@admin_required
def payment_create(request):
    if request.method == 'POST':
        # Process the form data
        order_id = request.POST.get('order')
        amount = request.POST.get('amount')
        payment_method = request.POST.get('payment_method')
        payment_status = request.POST.get('payment_status')
        transaction_id = request.POST.get('transaction_id')
        notes = request.POST.get('notes')
        payment_date = request.POST.get('payment_date')
        
        # Handle receipt image upload
        receipt_image = request.FILES.get('receipt_image')
        
        # Create the payment object
        payment = Payment()
        
        # Set order if provided
        if order_id:
            try:
                order = Order.objects.get(id=order_id)
                payment.order = order
            except Order.DoesNotExist:
                messages.error(request, "The selected order does not exist.")
                return redirect('admin_panel:payment_create')
        
        # Set payment details
        payment.amount = amount
        payment.payment_method = payment_method
        payment.payment_status = payment_status
        payment.transaction_id = transaction_id
        payment.notes = notes
        
        # Set payment date if provided
        if payment_date:
            try:
                payment_date = datetime.strptime(payment_date, '%Y-%m-%d').date()
                payment.created_at = datetime.combine(payment_date, datetime.min.time())
            except ValueError:
                messages.error(request, "Invalid date format. Please use YYYY-MM-DD.")
                return redirect('admin_panel:payment_create')
        
        # Save the payment
        payment.save()
        
        # Handle receipt image if provided
        if receipt_image:
            payment.receipt_image = receipt_image
            payment.save()
        
        messages.success(request, f"Payment #{payment.id} has been recorded successfully.")
        return redirect('admin_panel:payment_detail', pk=payment.id)
    
    # Get all orders for the dropdown
    orders = Order.objects.all().order_by('-created_at')
    
    # Create a form context
    form = {
        'orders': orders
    }
    
    return render(request, 'admin_panel/payments/create.html', {'form': form})

# Payment Reminder Views
@admin_required
def payment_reminders(request):
    # Get pending payments
    pending_payments = Payment.objects.filter(payment_status='pending')
    
    # Apply filters
    status = request.GET.get('status')
    days_overdue = request.GET.get('days_overdue')
    
    if status == 'reminder_sent':
        pending_payments = pending_payments.filter(paymentreminder__isnull=False).distinct()
    elif status == 'pending':
        pending_payments = pending_payments.filter(paymentreminder__isnull=True)
    
    # Calculate days overdue and add to context
    today = datetime.now().date()
    payments_with_context = []
    
    for payment in pending_payments:
        # Calculate due date (7 days after order date)
        due_date = payment.created_at.date() + timedelta(days=7)
        days_overdue_count = (today - due_date).days if today > due_date else 0
        
        # Filter by days overdue if specified
        if days_overdue and days_overdue_count < int(days_overdue):
            continue
        
        # Get last reminder date
        try:
            last_reminder = PaymentReminder.objects.filter(payment=payment).latest('sent_date').sent_date
        except:
            last_reminder = None
        
        payments_with_context.append({
            'id': payment.id,
            'order': payment.order,
            'amount': payment.amount,
            'due_date': due_date,
            'days_overdue': days_overdue_count,
            'last_reminder': last_reminder
        })
    
    return render(request, 'admin_panel/payments/reminders.html', {
        'payments': payments_with_context
    })

@admin_required
@require_POST
def send_payment_reminder(request):
    payment_ids = request.POST.get('payment_ids', '').split(',')
    subject = request.POST.get('subject')
    message_template = request.POST.get('message')
    
    for payment_id in payment_ids:
        try:
            payment = Payment.objects.get(pk=payment_id)
            customer = payment.order.customer
            
            # Replace placeholders in template
            message = message_template
            message = message.replace('[Customer Name]', customer.user.get_full_name())
            message = message.replace('[Order ID]', str(payment.order.id))
            message = message.replace('[Amount]', str(payment.amount))
            
            # Send email (placeholder for actual email sending)
            # send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [customer.user.email])
            
            # Record the reminder
            PaymentReminder.objects.create(
                payment=payment,
                sent_by=request.user,
                subject=subject,
                message=message
            )
        except Payment.DoesNotExist:
            continue
    
    return JsonResponse({'status': 'success'})

# Reports Views
@admin_required
def sales_report(request):
    # Get date range from request or default to last 30 days
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    today = datetime.now().date()
    if start_date_str:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    else:
        start_date = today - timedelta(days=30)
        
    if end_date_str:
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    else:
        end_date = today
    
    # Get orders in date range
    orders = Order.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    ).select_related('customer').prefetch_related('orderitem_set__product')

    # Calculate total sales (Order uses total_amount, not the legacy total_cost).
    total_sales = orders.aggregate(total=Sum('total_amount'))['total'] or 0

    # Group revenue by product category using the order items, since an Order
    # no longer maps to a single product (the old OrderPlaced model did).
    category_labels = dict(Product._meta.get_field('category').choices)
    category_sales = {}
    for order in orders:
        for item in order.orderitem_set.all():
            label = category_labels.get(item.product.category, item.product.category)
            category_sales[label] = category_sales.get(label, 0) + item.total_price

    return render(request, 'admin_panel/reports/sales.html', {
        'orders': orders,
        'total_sales': total_sales,
        'category_sales': category_sales,
        'start_date': start_date,
        'end_date': end_date
    })

@admin_required
def inventory_report(request):
    inventories = Inventory.objects.all()
    low_stock = inventories.filter(quantity__lte=F('low_stock_threshold'))
    
    # Group by category
    category_inventory = {}
    for inv in inventories:
        category = inv.product.category
        if category in category_inventory:
            category_inventory[category] += inv.quantity
        else:
            category_inventory[category] = inv.quantity
    
    return render(request, 'admin_panel/reports/inventory.html', {
        'inventories': inventories,
        'low_stock': low_stock,
        'category_inventory': category_inventory
    })

@admin_required
def payment_export(request):
    # Start with all payments
    payments = Payment.objects.all().order_by('-created_at')
    
    # Apply the same filters as in the payment_list view
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        payments = payments.filter(
            Q(transaction_id__icontains=search_query) |
            Q(stripe_checkout_id__icontains=search_query) |
            Q(stripe_payment_intent_id__icontains=search_query) |
            Q(order__id__icontains=search_query)
        )
    
    # Filter by payment method
    payment_method = request.GET.get('payment_method', '')
    if payment_method:
        payments = payments.filter(payment_method=payment_method)
    
    # Filter by payment status
    payment_status = request.GET.get('payment_status', '')
    if payment_status:
        payments = payments.filter(payment_status=payment_status)
    
    # Filter by date range
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if date_from:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        payments = payments.filter(created_at__date__gte=date_from)
    
    if date_to:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        # Add one day to include the end date fully
        date_to = date_to + timedelta(days=1)
        payments = payments.filter(created_at__date__lt=date_to)
    
    # Filter by amount range
    amount_min = request.GET.get('amount_min', '')
    amount_max = request.GET.get('amount_max', '')
    
    if amount_min:
        payments = payments.filter(amount__gte=float(amount_min))
    
    if amount_max:
        payments = payments.filter(amount__lte=float(amount_max))
    
    # Filter by payment type
    payment_type = request.GET.get('payment_type', '')
    if payment_type == 'order':
        payments = payments.filter(order__isnull=False)
    elif payment_type == 'refund':
        payments = payments.filter(payment_status='refunded')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="payments_export_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Payment ID', 'Order ID', 'Amount', 'Method', 'Status', 'Transaction ID', 'Date', 'Customer', 'Notes'])
    
    for payment in payments:
        writer.writerow([
            payment.id,
            payment.order.id if payment.order else 'N/A',
            payment.amount,
            payment.get_payment_method_display(),
            payment.get_payment_status_display(),
            payment.transaction_id or 'N/A',
            payment.created_at.strftime('%Y-%m-%d %H:%M'),
            payment.order.customer.name if payment.order and payment.order.customer else 'N/A',
            payment.notes or ''
        ])
    
    return response

@admin_required
def export_report(request, report_type):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    
    if report_type == 'sales':
        # Get date range from request or default to last 30 days
        start_date_str = request.GET.get('start_date')
        end_date_str = request.GET.get('end_date')
        
        today = datetime.now().date()
        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        else:
            start_date = today - timedelta(days=30)
            
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        else:
            end_date = today
        
        # Get orders in date range
        orders = Order.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).select_related('customer')
        
        writer.writerow(['Order ID', 'Customer', 'Date', 'Status', 'Payment Status', 'Total Amount'])
        for order in orders:
            writer.writerow([
                order.id,
                order.customer.name,
                order.created_at.strftime('%Y-%m-%d %H:%M'),
                order.get_status_display() if hasattr(order, 'get_status_display') else order.status,
                order.get_payment_status_display() if hasattr(order, 'get_payment_status_display') else order.payment_status,
                order.total_amount
            ])
    
    elif report_type == 'orders':
        # Start with all orders
        orders = Order.objects.all().order_by('-created_at').prefetch_related('orderitem_set')
        
        # Apply filters from request parameters
        order_id = request.GET.get('order_id', '')
        if order_id:
            orders = orders.filter(id=order_id)
        
        customer_query = request.GET.get('customer', '')
        if customer_query:
            orders = orders.filter(
                Q(customer__name__icontains=customer_query) |
                Q(customer__user__email__icontains=customer_query)
            )
        
        status_filter = request.GET.get('status', '')
        if status_filter:
            orders = orders.filter(status=status_filter)
        
        payment_status = request.GET.get('payment_status', '')
        if payment_status:
            orders = orders.filter(payment_status=payment_status)
        
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                orders = orders.filter(created_at__date__gte=date_from)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                orders = orders.filter(created_at__date__lte=date_to)
            except ValueError:
                pass
        
        # Write CSV header
        writer.writerow(['Order ID', 'Customer', 'Email', 'Date', 'Status', 'Payment Status', 'Total Amount', 
                        'Shipping Address', 'City', 'Division', 'Zipcode', 'Notes'])
        
        # Write order data
        for order in orders:
            writer.writerow([
                order.id,
                order.customer.name,
                order.customer.user.email,
                order.created_at.strftime('%Y-%m-%d %H:%M'),
                order.get_status_display() if hasattr(order, 'get_status_display') else order.status,
                order.get_payment_status_display() if hasattr(order, 'get_payment_status_display') else order.payment_status,
                order.total_amount,
                order.shipping_address,
                order.shipping_city,
                order.shipping_division,
                order.shipping_zipcode,
                order.notes or ''
            ])
    
    elif report_type == 'inventory':
        inventories = Inventory.objects.all()
        
        writer.writerow(['Product', 'Category', 'Quantity', 'Low Stock Threshold', 'Supplier', 'Expiry Date'])
        for inv in inventories:
            writer.writerow([
                inv.product.title,
                inv.product.get_category_display(),
                inv.quantity,
                inv.low_stock_threshold,
                inv.supplier or 'N/A',
                inv.expiry_date.strftime('%Y-%m-%d') if inv.expiry_date else 'N/A'
            ])
    
    elif report_type == 'customers':
        # Get all customers as base queryset
        customers = Customer.objects.all()
        
        # Apply the same filters as in the customer_list view
        search_query = request.GET.get('search', '')
        if search_query:
            customers = customers.filter(
                Q(name__icontains=search_query) |
                Q(user__email__icontains=search_query) |
                Q(mobile__icontains=search_query)
            )
        
        status_filter = request.GET.get('status', '')
        if status_filter == 'active':
            customers = customers.filter(is_active=True)
        elif status_filter == 'inactive':
            customers = customers.filter(is_active=False)
        
        # Apply sorting
        sort_by = request.GET.get('sort', 'recent')
        if sort_by == 'recent':
            customers = customers.order_by('-created_at')
        elif sort_by == 'oldest':
            customers = customers.order_by('created_at')
        elif sort_by == 'name':
            customers = customers.order_by('name')
        
        writer.writerow(['ID', 'Name', 'Email', 'Mobile', 'Address', 'City', 'Division', 'Zipcode', 'Status', 'Registered Date', 'Total Orders'])
        for customer in customers:
            order_count = Order.objects.filter(customer=customer).count()
            writer.writerow([
                customer.id,
                customer.name,
                customer.user.email,
                customer.mobile,
                customer.locality,
                customer.city,
                customer.division,
                customer.zipcode,
                'Active' if customer.is_active else 'Inactive',
                customer.created_at.strftime('%Y-%m-%d') if customer.created_at else 'N/A',
                order_count
            ])
    
    elif report_type == 'staff':
        # Get all staff members
        from .models import Staff, SalaryPayment
        staff_members = Staff.objects.all()
        
        # Apply filters if present
        search_query = request.GET.get('search', '')
        if search_query:
            staff_members = staff_members.filter(
                Q(name__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(contact__icontains=search_query) |
                Q(phone__icontains=search_query)
            )
        
        role_filter = request.GET.get('role', '')
        if role_filter:
            staff_members = staff_members.filter(role=role_filter)
        
        status_filter = request.GET.get('status', '')
        if status_filter == 'active':
            staff_members = staff_members.filter(is_active=True)
        elif status_filter == 'inactive':
            staff_members = staff_members.filter(is_active=False)
            
        writer.writerow(['ID', 'Employee ID', 'Name', 'Role', 'Email', 'Phone', 'Contact', 'Address', 'Salary', 'Payment Date', 'Join Date', 'Status', 'Notes'])
        for staff in staff_members:
            writer.writerow([
                staff.id,
                staff.employee_id or 'N/A',
                staff.name,
                staff.get_role_display(),
                staff.email or 'N/A',
                staff.phone or 'N/A',
                staff.contact,
                staff.address,
                staff.salary,
                staff.payment_date,
                staff.join_date.strftime('%Y-%m-%d') if hasattr(staff, 'join_date') and staff.join_date else staff.joining_date.strftime('%Y-%m-%d'),
                'Active' if staff.is_active else 'Inactive',
                staff.notes or 'N/A'
            ])
    
    return response
