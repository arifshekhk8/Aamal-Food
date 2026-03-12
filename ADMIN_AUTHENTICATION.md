# Admin Panel Authentication System

## Overview

This document describes the implementation of a separate authentication system for the admin panel in the Amal Foods application. The system ensures that admin users have a dedicated login flow that is separate from regular customer authentication.

## Components

### 1. Custom Authentication Backend

Location: `admin_panel/auth.py`

The `AdminAuthBackend` class provides a custom authentication mechanism that validates admin credentials and ensures only staff, superusers, or users with staff profiles can access the admin panel.

### 2. Custom Login Form

Location: `admin_panel/forms.py`

The `AdminLoginForm` extends Django's `AuthenticationForm` with custom styling and validation specific to admin users.

### 3. Login Template

Location: `admin_panel/templates/admin_panel/login.html`

A dedicated login template for admin users that extends the base template and provides a form for authentication.

### 4. Custom Decorator

Location: `admin_panel/decorators.py`

The `admin_required` decorator combines Django's `login_required` and `user_passes_test` decorators to ensure that only authenticated admin users can access protected views. It redirects unauthenticated users to the admin login page.

### 5. Authentication Configuration

Location: `ec/settings.py`

The `AUTHENTICATION_BACKENDS` setting includes both the custom `AdminAuthBackend` and Django's default authentication backend.

## URL Configuration

Location: `admin_panel/urls.py`

```python
# Authentication URLs
path('login/', auth_views.LoginView.as_view(
    template_name='admin_panel/login.html',
    authentication_form=AdminLoginForm,
    redirect_authenticated_user=True
), name='login'),
path('logout/', auth_views.LogoutView.as_view(next_page='admin_panel:login'), name='logout'),
```

## Usage

### Protecting Views

To protect admin views, use the `@admin_required` decorator:

```python
from .decorators import admin_required

@admin_required
def dashboard(request):
    # View logic here
    return render(request, 'admin_panel/dashboard.html', context)
```

### Authentication Flow

1. Admin users navigate to `/admin_panel/login/`
2. The custom login form is displayed
3. Upon successful authentication, the user is redirected to the admin dashboard
4. If authentication fails, appropriate error messages are displayed
5. Unauthenticated users attempting to access protected views are redirected to the login page

## Session Separation

The implementation ensures that admin and customer sessions remain separate through:

1. Dedicated login/logout URLs for admin users
2. Custom authentication backend that validates admin credentials
3. Separate templates and forms for admin authentication

## Security Considerations

- The system validates that users have appropriate permissions (staff, superuser, or staff profile)
- Login attempts are validated through Django's built-in authentication system
- Failed login attempts display generic error messages to prevent information disclosure
- Sessions are managed securely through Django's session framework

## Maintenance

When adding new admin views, ensure they are protected with the `@admin_required` decorator to maintain security throughout the admin panel.