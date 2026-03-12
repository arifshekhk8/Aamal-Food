from django.urls import path
from django.contrib import admin
from . import views
from . import api_views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_view
from .forms import LoginForm, MyPasswordResetForm, MyPasswordChangeForm, SetPasswordForm

urlpatterns = [
    path('', views.home, name='home' ),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),

    # Category and Product Detail Views
    path('category/<slug:val>', views.CategoryView.as_view(), name='category'),
    path('category-title/<val>', views.CategoryTitle.as_view(), name='category-title'),
    path('product-detail/<int:pk>', views.ProductDetail.as_view(), name='product-detail'),

    # Add to cart
    path('add-to-cart/', views.add_to_cart, name='add-to-cart'),
    path('cart/', views.show_cart, name='showcart'),
    path('pluscart/', views.plus_cart),
    path('minuscart/', views.minus_cart),
    path('removecart/', views.remove_cart),

    # Wishlist
    path('wishlist/', views.show_wishlist, name='showwishlist'),
    path('pluswishlist/', views.plus_wishlist),
    path('minuswishlist/', views.minus_wishlist),

    # place order
    path('checkout/', views.checkout.as_view(), name='checkout'),
    path('orders/', views.orders, name='orders'),

    # Search
    path('search/', views.search, name='search'),

    # Customer Registration View
    path('signup/', views.CustomerRegistrationView.as_view(), name='customerregistration'),

    # Customer Login View
    path('accounts/login/', auth_view.LoginView.as_view(template_name= 'app/login.html', authentication_form = LoginForm), name='login'),
    # Customer Profile View
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('address/', views.address, name='address'),
    path('updateAddress/<int:pk>', views.updateAddress.as_view(), name='updateAddress'),

    # Password Reset View
    path('password_reset/', auth_view.PasswordResetView.as_view(template_name='app/password_reset.html', form_class=MyPasswordResetForm) , name='password_reset'),

    path('password_reset/done/', auth_view.PasswordResetDoneView.as_view(template_name='app/password_reset_done.html'), name='password_reset_done'),

    path('password_reset_confirm/<uidb64>/<token>/', 
         auth_view.PasswordResetConfirmView.as_view(template_name='app/password_reset_confirm.html', form_class=SetPasswordForm), 
         name='password_reset_confirm'),
    
    path('password_reset_complete/', auth_view.PasswordResetCompleteView.as_view(template_name='app/password_reset_complete.html'), name='password_reset_complete'),

    # Password Change View
    path('passwordchange/', auth_view.PasswordChangeView.as_view(template_name='app/changepassword.html', form_class=MyPasswordChangeForm, success_url ='/passwordchangedone'), 
    name='passwordchange'),
    path('passwordchangedone/', auth_view.PasswordChangeDoneView.as_view(template_name='app/passwordchangedone.html'), name='passwordchangedone'),

    # logout view
    path('logout/', auth_view.LogoutView.as_view(next_page='login'), name='logout'),


    # Payment URLs (SSLCOMMERZ)
    path("payment/initiate/", views.initiate_payment, name="initiate_payment"),
    path("payment/success/", views.payment_success, name="payment_success"),
    path("payment/fail/", views.payment_fail, name="payment_fail"),
    path("payment/cancel/", views.payment_cancel, name="payment_cancel"),
    path("payment/ipn/", views.payment_ipn, name="payment_ipn"),

    # API Endpoints for Order and Checkout
    path("api/orders/create/", api_views.create_order_api, name="api_create_order"),
    path("api/orders/<int:order_id>/", api_views.get_order_api, name="api_get_order"),
    path("api/orders/", api_views.get_orders_api, name="api_get_orders"),
    path("api/payment/success/", api_views.payment_success_api, name="api_payment_success"),
    path("api/payment/cancel/", api_views.payment_cancel_api, name="api_payment_cancel"),
    path("stripe/webhook/", api_views.stripe_webhook, name="stripe_webhook"),


]+static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 

admin.site.site_header = "Amal Foods Admin"
admin.site.site_title = "Amal Foods Admin Portal"
admin.site.index_title = "Welcome to Amal Foods Admin Portal"