from django.contrib.auth.decorators import login_required, user_passes_test
from functools import wraps

def admin_required(view_func):
    """
    Custom decorator that combines login_required and user_passes_test
    with the admin_panel:login URL.
    """
    # Define the check function
    def check_admin(user):
        # Check if user is authenticated
        if not user.is_authenticated:
            return False
        
        # Check if user is staff, superuser, or has a staff profile
        return user.is_staff or user.is_superuser or hasattr(user, 'staff_profile')
    
    # Apply both decorators with the admin login URL
    decorated_view = login_required(login_url='admin_panel:login')(view_func)
    decorated_view = user_passes_test(check_admin, login_url='admin_panel:login')(decorated_view)
    
    return decorated_view