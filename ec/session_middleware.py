from django.conf import settings
from django.contrib.sessions.middleware import SessionMiddleware

class AdminSessionMiddleware(SessionMiddleware):
    """
    Middleware that handles separate session cookies for admin and user interfaces.
    
    This middleware extends Django's SessionMiddleware to create separate session
    cookies for the admin panel and the user-facing site, preventing session conflicts
    between the two interfaces.
    """
    
    def process_request(self, request):
        # Check if the request path starts with /admin_panel/
        if request.path.startswith('/admin_panel/'):
            # Use a different session cookie name for admin panel
            settings.SESSION_COOKIE_NAME = 'admin_sessionid'
        else:
            # Use the default session cookie name for user-facing site
            settings.SESSION_COOKIE_NAME = 'user_sessionid'
        
        # Call the parent class's process_request method
        super().process_request(request)
    
    def process_response(self, request, response):
        # Check if the request path starts with /admin_panel/
        if request.path.startswith('/admin_panel/'):
            # Use a different session cookie name for admin panel
            settings.SESSION_COOKIE_NAME = 'admin_sessionid'
        else:
            # Use the default session cookie name for user-facing site
            settings.SESSION_COOKIE_NAME = 'user_sessionid'
        
        # Call the parent class's process_response method
        return super().process_response(request, response)