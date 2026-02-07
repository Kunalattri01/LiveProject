from django.shortcuts import redirect
from django.urls import reverse
from django.template.response import TemplateResponse
from Database.models import UserPermissions
from django.conf import settings

class LoginRequiredMiddleware:
    """
    Middleware that requires a user to be logged in to access any page.
    It checks if 'userid' is in the session to determine if the user is logged in.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # List of URLs that don't require login
        excluded_urls = [reverse('LoginPage'), reverse('logout'), reverse('DashboardPage'),reverse('VendorEntryPage')]

        static_url = settings.STATIC_URL
        media_url = settings.MEDIA_URL

        # Check if the request path is not in the excluded URLs
        # if request.path not in excluded_urls:

        # Check if the request path is not in the excluded URLs and doesn't start with static or media URLs
        if not (request.path.startswith(static_url) or request.path.startswith(media_url) or request.path in excluded_urls):
            # Check if 'userid' is in the session
            if 'userid' not in request.session:
                # Redirect to the login page if 'userid' is not in the session
                return redirect('LoginPage')

            # Fetch user permissions if 'userid' is in the session
            user_id = request.session.get('userid')
            current_url_path = request.path
            base_rights = UserPermissions.objects.filter(
                user_id=user_id,
                perm_type='Base',
                menu_code__url=current_url_path,
                deleted=False
            ).values_list('perm_code__perm_name', flat=True)

            # Set base rights on the request object
            request.base_rights = list(base_rights)  # Ensure it's a list for compatibility

            # If no base rights are found, redirect to the login page
            if not request.base_rights:
                return redirect('LoginPage')
# 
        # Process the request and get the response
        response = self.get_response(request)

        # Ensure that response is valid and is not None
        if response is None:
            raise ValueError("Response from get_response is None")

        # Add base_rights to the template context if response is a TemplateResponse
        if isinstance(response, TemplateResponse):
            response.context_data['base_rights'] = request.base_rights

        return response
