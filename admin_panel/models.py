from django.db import models
from django.contrib.auth.models import User
from app1.models import Product, Customer, Order, OrderItem, Payment

# Staff Management Models
ROLE_CHOICES = (
    ('admin', 'Admin'),
    ('delivery', 'Delivery Staff'),
    ('kitchen', 'Kitchen Staff'),
    ('support', 'Customer Support'),
)

class Staff(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    name = models.CharField(max_length=100)
    employee_id = models.CharField(max_length=20, blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    contact = models.CharField(max_length=15)
    address = models.TextField()
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    join_date = models.DateField(auto_now_add=True)
    joining_date = models.DateField(auto_now_add=True)
    payment_date = models.IntegerField(default=1, help_text="Day of month when salary is paid")
    photo = models.ImageField(upload_to='staff_photos', blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} - {self.role}"
        
    def get_role_display(self):
        return dict(ROLE_CHOICES).get(self.role, self.role)

class SalaryPayment(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='salary_payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=50)
    reference_number = models.CharField(max_length=100, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.staff.name} - {self.payment_date}"

# Inventory Management Models
class Inventory(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory')
    quantity = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=10)
    last_restocked = models.DateTimeField(auto_now=True)
    expiry_date = models.DateField(null=True, blank=True)  # For perishable items
    supplier = models.CharField(max_length=100, blank=True, null=True)
    supplier_contact = models.CharField(max_length=15, blank=True, null=True)
    
    def __str__(self):
        return f"{self.product.title} - {self.quantity} in stock"
    
    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold

class InventoryLog(models.Model):
    ACTION_CHOICES = (
        ('add', 'Stock Added'),
        ('remove', 'Stock Removed'),
        ('adjust', 'Stock Adjusted'),
    )
    
    inventory = models.ForeignKey(Inventory, on_delete=models.CASCADE, related_name='logs')
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    quantity = models.IntegerField()  # Can be negative for removals
    timestamp = models.DateTimeField(auto_now_add=True)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.inventory.product.title} - {self.action} - {self.quantity}"

# Delivery Management
class DeliveryAssignment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='delivery')
    delivery_staff = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'delivery'})
    assigned_date = models.DateTimeField(auto_now_add=True)
    estimated_delivery = models.DateTimeField()
    actual_delivery = models.DateTimeField(null=True, blank=True)
    delivery_notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Order #{self.order.id} - {self.delivery_staff.name if self.delivery_staff else 'Unassigned'}"

# Payment Verification
class PaymentVerification(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Verification'),
        ('verified', 'Verified'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name='verification')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    verification_date = models.DateTimeField(null=True, blank=True)
    receipt_image = models.ImageField(upload_to='payment_receipts', null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Payment #{self.payment.id} - {self.status}"


# Payment History
class PaymentHistory(models.Model):
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payment_history')
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='history', null=True, blank=True)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = 'Payment histories'
    
    def __str__(self):
        return f"Order #{self.order.id} - {self.status} at {self.timestamp}"

class Refund(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    processed_date = models.DateTimeField(auto_now_add=True)
    reference_number = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return f"Refund for Payment #{self.payment.id} - {self.amount}"


class PaymentReminder(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='reminders')
    sent_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    sent_date = models.DateTimeField(auto_now_add=True)
    subject = models.CharField(max_length=255)
    message = models.TextField()
    
    def __str__(self):
        return f"Reminder for Payment #{self.payment.id} sent on {self.sent_date.strftime('%Y-%m-%d')}"
    
    class Meta:
        ordering = ['-sent_date']
