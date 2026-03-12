from django.contrib import admin
from .models import (
    Staff, SalaryPayment, Inventory, InventoryLog,
    DeliveryAssignment, PaymentVerification, Refund
)

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'contact', 'salary', 'is_active', 'joining_date')
    list_filter = ('role', 'is_active')
    search_fields = ('name', 'contact')

@admin.register(SalaryPayment)
class SalaryPaymentAdmin(admin.ModelAdmin):
    list_display = ('staff', 'amount', 'payment_date', 'payment_method', 'reference_number')
    list_filter = ('payment_date', 'payment_method')
    search_fields = ('staff__name', 'reference_number')

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('product', 'quantity', 'low_stock_threshold', 'last_restocked', 'expiry_date', 'supplier')
    list_filter = ('last_restocked', 'expiry_date')
    search_fields = ('product__title', 'supplier')

@admin.register(InventoryLog)
class InventoryLogAdmin(admin.ModelAdmin):
    list_display = ('inventory', 'action', 'quantity', 'timestamp', 'performed_by')
    list_filter = ('action', 'timestamp')
    search_fields = ('inventory__product__title', 'notes')

@admin.register(DeliveryAssignment)
class DeliveryAssignmentAdmin(admin.ModelAdmin):
    list_display = ('order', 'delivery_staff', 'assigned_date', 'estimated_delivery', 'actual_delivery')
    list_filter = ('assigned_date', 'estimated_delivery', 'actual_delivery')
    search_fields = ('order__id', 'delivery_staff__name', 'delivery_notes')

@admin.register(PaymentVerification)
class PaymentVerificationAdmin(admin.ModelAdmin):
    list_display = ('payment', 'status', 'verified_by', 'verification_date')
    list_filter = ('status', 'verification_date')
    search_fields = ('payment__transaction_id', 'notes')

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ('payment', 'amount', 'processed_by', 'processed_date', 'reference_number')
    list_filter = ('processed_date',)
    search_fields = ('payment__transaction_id', 'reference_number', 'reason')
