from django.db import models
from django.contrib.auth.models import User
# Create your models here.

CATEGORY_CHOICES = (
    ('BB', 'BREADS & BUNS'),
    ('CO', 'COOKIES'),
    ('SA', 'SAVOURIES'),
    ('CC', 'CELEBRATION CAKES'),
    ('DS', 'DRY SWEETS'),
    ('SW', 'SWEETS'),
)
DIV_CHOICES = (
    ('Barisal', 'Barisal'),
    ('Chattogram', 'Chattogram'),
    ('Dhaka', 'Dhaka'),
    ('Khulna', 'Khulna'),
    ('Mymensingh', 'Mymensingh'),
    ('Rajshahi', 'Rajshahi'),
    ('Rangpur', 'Rangpur'),
    ('Sylhet', 'Sylhet'),
)

class Product(models.Model):
    title = models.CharField(max_length=100)
    selling_price = models.FloatField()
    discounted_price = models.FloatField()
    description = models.TextField()
    category = models.CharField(choices=CATEGORY_CHOICES, max_length=2)
    product_image = models.ImageField(upload_to='product')  # Ensure the directory exists
    def __str__(self):
        return self.title

class Customer(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=50)
    locality = models.CharField(max_length=100)
    division = models.CharField(choices=DIV_CHOICES, max_length=50)
    city = models.CharField(max_length=50)
    mobile = models.IntegerField(default=0)
    zipcode = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    def __str__(self):
        return self.name

#add to cart section    
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    
    
    @property
    def total_cost(self):
        return self.quantity * self.product.discounted_price

STATUS_CHOICES = (
    ('Pending', 'Pending'),
    ('Accepted', 'Accepted'),
    ('Packed', 'Packed'),
    ('On The Way', 'On The Way'),
    ('Delivered', 'Delivered'),
    ('Cancel', 'Cancel'),
)


# Payment method choices
PAYMENT_METHOD_CHOICES = (
    ('online', 'Online Payment'),
    ('cash_on_delivery', 'Cash on Delivery'),
)

# Payment status choices
PAYMENT_STATUS_CHOICES = (
    ('pending', 'Pending'),
    ('verified', 'Verified'),
    ('failed', 'Failed'),
)

# Payment model
class Payment(models.Model):
    order = models.ForeignKey('Order', on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=100, unique=True, blank=True, null=True)
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True, null=True)
    stripe_checkout_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        if self.order:
            return f"Payment #{self.id} for Order #{self.order.id} - {self.amount}"
        return f"Payment #{self.id} - {self.amount}"
    
    @property
    def payment_type(self):
        """Determine the payment type based on related objects and status."""
        # Check if this is a refund payment
        if self.payment_status == 'refunded':
            return 'refund'
        
        # Check if this is an order payment
        if self.order:
            return 'order'
        
        # Check for salary payment relationship
        try:
            if hasattr(self, 'salary_payment') and self.salary_payment:
                return 'salary'
        except:
            pass
        
        # Check for supplier payment relationship
        try:
            if hasattr(self, 'supplier_payment') and self.supplier_payment:
                return 'supplier'
        except:
            pass
        
        # Check for refund relationship
        try:
            if hasattr(self, 'refunds') and self.refunds.exists():
                return 'refund'
        except:
            pass
        
        # Default to other if no specific type is determined
        return 'other'
        
    @property
    def reference_id(self):
        """Return the ID of the related object based on payment type."""
        if self.payment_type == 'order' and self.order:
            return self.order.id
        
        # For salary payments
        try:
            if self.payment_type == 'salary' and hasattr(self, 'salary_payment'):
                return self.salary_payment.staff.id
        except:
            pass
            
        # For supplier payments
        try:
            if self.payment_type == 'supplier' and hasattr(self, 'supplier_payment'):
                return self.supplier_payment.supplier.id
        except:
            pass
            
        # Default to payment ID if no specific reference
        return self.id
    

# Order status choices
ORDER_STATUS_CHOICES = (
    ('pending', 'Pending'),
    ('confirmed', 'Confirmed'),
    ('preparing', 'Preparing'),
    ('out_for_delivery', 'Out for Delivery'),
    ('delivered', 'Delivered'),
    ('canceled', 'Canceled'),
)

class Order(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    shipping_address = models.TextField()
    shipping_city = models.CharField(max_length=100)
    shipping_zipcode = models.CharField(max_length=20)
    shipping_division = models.CharField(max_length=100)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Order #{self.id} - {self.customer.name}"
    
    @property
    def get_order_items(self):
        return self.orderitem_set.all()

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Price at the time of purchase
    
    def __str__(self):
        return f"{self.quantity} x {self.product.title} in Order #{self.order.id}"
    
    @property
    def total_price(self):
        return self.quantity * self.price

class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user.username} - {self.product.title}"