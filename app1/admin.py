from django.contrib import admin
from .models import Customer, Product, Cart, Payment, Order, OrderItem, Wishlist
from django.urls import reverse
from django.utils.html import format_html
from django.contrib.auth.models import Group

# Register your models here.

@admin.register(Product)
class ProductModelAdmin(admin.ModelAdmin):
    list_display = ('id','title', 'selling_price', 'discounted_price', 'category', 'product_image')
    search_fields = ('title', 'category')
    list_filter = ('category',)

@admin.register(Customer)
class CustomerModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'locality', 'division', 'city', 'mobile', 'zipcode')

@admin.register(Cart)
class CartModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'products', 'quantity')
    def products(self, obj):
        link = reverse("admin:app1_product_change", args=[obj.product.pk])  # Adjust 'app1' to your app name
        return format_html('<a href="{}">{}</a>', link, obj.product.title)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False

@admin.register(Payment)
class PaymentModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_link', 'amount', 'payment_method', 'payment_status', 'transaction_id', 'created_at')
    list_filter = ('payment_status', 'payment_method', 'created_at')
    search_fields = ('order__id', 'transaction_id', 'stripe_checkout_id', 'stripe_payment_intent_id')
    readonly_fields = ('created_at', 'updated_at')
    
    def order_link(self, obj):
        if obj.order:
            link = reverse("admin:app1_order_change", args=[obj.order.pk])
            return format_html('<a href="{}">{}</a>', link, f"Order #{obj.order.id}")
        return "-"
    order_link.short_description = 'Order'

@admin.register(Order)
class OrderModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'total_amount', 'created_at', 'status', 'payment_status')
    list_filter = ('status', 'payment_status', 'created_at')
    search_fields = ('id', 'customer__name', 'customer__user__username', 'shipping_address')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('customer', 'status', 'total_amount', 'payment_status', 'created_at', 'updated_at')
        }),
        ('Shipping Details', {
            'fields': ('shipping_address', 'shipping_city', 'shipping_division', 'shipping_zipcode', 'notes')
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        if obj: # editing an existing object
            return self.readonly_fields + ('customer', 'total_amount')
        return self.readonly_fields

@admin.register(OrderItem)
class OrderItemModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_link', 'product_link', 'quantity', 'price', 'item_total')
    list_filter = ('order__status',)
    search_fields = ('order__id', 'product__title')
    readonly_fields = ('order', 'product', 'quantity', 'price')
    
    def order_link(self, obj):
        link = reverse("admin:app1_order_change", args=[obj.order.pk])
        return format_html('<a href="{}">{}</a>', link, f"Order #{obj.order.id}")
    order_link.short_description = 'Order'
    
    def product_link(self, obj):
        link = reverse("admin:app1_product_change", args=[obj.product.pk])
        return format_html('<a href="{}">{}</a>', link, obj.product.title)
    product_link.short_description = 'Product'
    
    def item_total(self, obj):
        return obj.quantity * obj.price
    item_total.short_description = 'Total'

@admin.register(Wishlist)
class WishlistModelAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'products')
    def products(self, obj):
        link = reverse("admin:app1_product_change", args=[obj.product.pk])  # Adjust 'app1' to your app name
        return format_html('<a href="{}">{}</a>', link, obj.product.title)
    
admin.site.unregister(Group)