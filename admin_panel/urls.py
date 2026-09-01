from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import AdminLoginForm

app_name = 'admin_panel'

urlpatterns = [
    # Authentication
    path('login/', views.AdminLoginView.as_view(
        template_name='admin_panel/login.html',
        authentication_form=AdminLoginForm,
        redirect_authenticated_user=True,
        # Without this, LoginView falls back to the site-wide
        # LOGIN_REDIRECT_URL ('/profile/'), which is the customer profile
        # page — wrong destination for an admin login.
        next_page='admin_panel:dashboard',
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='admin_panel:login'), name='logout'),
    
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Inventory Management
    path('inventory/', views.inventory_list, name='inventory_list'),
    path('inventory/add/', views.add_inventory, name='inventory_add'),
    path('inventory/<int:pk>/update/', views.update_inventory, name='update_inventory'),
    path('inventory/<int:pk>/delete/', views.delete_inventory, name='delete_inventory'),
    path('inventory/logs/', views.inventory_logs, name='inventory_logs'),
    path('inventory/<int:pk>/log/', views.inventory_log, name='inventory_log'),
    path('inventory/<int:pk>/update-stock/', views.inventory_update_stock, name='inventory_update_stock'),
    path('inventory/export/', views.export_report, {'report_type': 'inventory'}, name='inventory_export'),
    
    # Staff Management
    path('staff/', views.staff_list, name='staff_list'),
    path('staff/add/', views.add_staff, name='staff_add'),
    path('staff/<int:pk>/detail/', views.staff_detail, name='staff_detail'),
    path('staff/<int:pk>/update/', views.update_staff, name='update_staff'),
    path('staff/<int:pk>/delete/', views.delete_staff, name='delete_staff'),
    path('staff/<int:pk>/deactivate/', views.staff_deactivate, name='staff_deactivate'),
    path('staff/<int:pk>/salary/', views.salary_payment, name='salary_payment'),
    path('staff/salary/', views.salary_management, name='salary_management'),
    path('staff/salary/pay/', views.pay_salary, name='pay_salary'),
    path('staff/export/', views.export_report, {'report_type': 'staff'}, name='staff_export'),
    
    # Customer Management
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/<int:pk>/detail/', views.customer_detail, name='customer_detail'),
    path('customers/<int:pk>/edit/', views.customer_edit, name='customer_edit'),
    path('customers/<int:pk>/deactivate/', views.customer_deactivate, name='customer_deactivate'),
    path('customers/<int:pk>/activate/', views.customer_activate, name='customer_activate'),
    path('customers/create/', views.customer_create, name='customer_create'),
    path('customers/export/', views.export_report, {'report_type': 'customers'}, name='customer_export'),
    
    # Order Management
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:pk>/detail/', views.order_detail, name='order_detail'),
    path('orders/<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('orders/<int:pk>/cancel/', views.order_cancel, name='order_cancel'),
    path('orders/<int:pk>/update-status/', views.update_order_status, name='order_update_status'),
    path('orders/<int:pk>/update-payment/', views.order_update_payment, name='order_update_payment'),
    path('orders/<int:pk>/invoice/', views.order_invoice, name='order_invoice'),
    path('orders/<int:pk>/verify-payment/', views.order_verify_payment, name='order_verify_payment'),
    path('orders/<int:pk>/assign-staff/', views.order_assign_staff, name='order_assign_staff'),
    path('orders/assign-delivery/', views.assign_delivery, name='assign_delivery'),
    path('orders/create/', views.order_create, name='order_create'),
    path('orders/export/', views.export_report, {'report_type': 'orders'}, name='order_export'),
    
    # Payment Management
    path('payments/', views.payment_list, name='payment_list'),
    path('payments/analytics/', views.payment_analytics, name='payment_analytics'),
    path('payments/analytics/data/', views.payment_analytics_data, name='payment_analytics_data'),
    path('payments/reminders/', views.payment_reminders, name='payment_reminders'),
    path('payments/send-reminder/', views.send_payment_reminder, name='send_payment_reminder'),
    path('payments/<int:pk>/', views.payment_detail, name='payment_detail'),
    path('payments/<int:pk>/edit/', views.payment_edit, name='payment_edit'),
    path('payments/<int:pk>/verify/', views.verify_payment, name='verify_payment'),
    path('payments/<int:pk>/receipt/', views.generate_receipt, name='payment_receipt'),
    path('payments/<int:pk>/generate-receipt/', views.generate_receipt, name='generate_receipt'),
    path('payments/<int:pk>/refund/', views.process_refund, name='process_refund'),
    path('payments/<int:pk>/delete/', views.payment_delete, name='payment_delete'),
    
    # Reports
    path('reports/sales/', views.sales_report, name='sales_report'),
    path('reports/inventory/', views.inventory_report, name='inventory_report'),
    path('reports/export/<str:report_type>/', views.export_report, name='export_report'),
    
    # Payment Management
    path('payments/create/', views.payment_create, name='payment_create'),
    path('payments/export/', views.payment_export, name='payment_export'),
]