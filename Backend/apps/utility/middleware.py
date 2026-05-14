from django.http import HttpResponseRedirect
from django.urls import reverse
from django.conf import settings
from tenant_users.tenants.middleware import TenantAccessMiddleware

import logging
request_logger = logging.getLogger("requests")

class CustomTenantAccessMiddleware(TenantAccessMiddleware):
    def has_tenant_access(self, request):
        if not request.user.is_authenticated:
            return True  # Allow to proceed → LoginRequiredMixin will redirect to login

        # Use the original check (global membership)
        return request.user.tenants.filter(pk=request.tenant.pk).exists()

    def __call__(self, request):
        if not self.has_tenant_access(request):
            # Instead of raising 404, redirect to public login
            login_url = settings.LOGIN_URL  # e.g., '/mainadmin/' or whatever your public login is
            
            return HttpResponseRedirect(login_url)

        return self.get_response(request)
    
# ---------------------------------------------------------------------------------------------
# REQUEST ERROR MIDDLEWARE
# ---------------------------------------------------------------------------------------------

class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        request_logger.info(
            f"{request.method} {request.path} "
            f"status={response.status_code} "
            f"ip={request.META.get('REMOTE_ADDR')}"
        )
        return response