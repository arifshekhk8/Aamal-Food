from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.contrib.auth.models import User

class AdminAuthBackend(ModelBackend):
    """
    Custom authentication backend for admin panel.
    
    This backend ensures that admin authentication is handled separately
    from user authentication, preventing session conflicts.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        # Get the user model
        UserModel = get_user_model()
        
        try:
            # Try to find the user by username
            user = UserModel.objects.get(username=username)
            
            # Check if the user is staff or superuser
            if not (user.is_staff or user.is_superuser):
                return None
                
            # Check the password
            if user.check_password(password):
                return user
        except UserModel.DoesNotExist:
            # No user with this username
            return None
        
        return None