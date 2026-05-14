# public/views.py  (or wherever you put the login view)
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy, reverse
from django.shortcuts import redirect
from django_tenants.utils import get_tenant_model
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import *
from django.shortcuts import render, redirect
from django.shortcuts import render
from apps.utility.utility import sendResponseScreen
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from apps.console.services import *
from django.http import HttpResponseRedirect
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.http import FileResponse, Http404
from django.conf import settings
import os  
Tenant = get_tenant_model()
logger = logging.getLogger(__name__)


def _is_bare_local_host(host):
    host_without_port = (host or '').split(':')[0].lower()
    return host_without_port in {'localhost', '127.0.0.1', '0.0.0.0'}


def _should_redirect_public_console_to_base_domain(request):
    tenant = getattr(request, 'tenant', None)
    if not tenant or getattr(tenant, 'schema_name', None) != settings.PUBLIC_SCHEMA_NAME:
        return False

    request_host = request.get_host()
    base_domain = getattr(settings, 'BASE_DOMAIN', '')
    return _is_bare_local_host(request_host) and bool(base_domain)


def _public_console_base_domain_url(request):
    scheme = request.scheme
    base_domain = getattr(settings, 'BASE_DOMAIN', request.get_host())
    return f"{scheme}://{base_domain}{request.get_full_path()}"


def render_react_console(request, scope):
    if _should_redirect_public_console_to_base_domain(request):
        return redirect(_public_console_base_domain_url(request))

    return render(request, 'react/console.html', {'console_scope': scope})

# ===================================================================================================
# PAGE ROUTES
# ===================================================================================================
def password_reset_expired(request):
    return render(request, 'base/link_expired.html')  # adjust path if needed

class MainAdminDashboardView(LoginRequiredMixin, View):
    login_url = '/mainadmin/'

    def get(self, request, subdomain=None):
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'

        pageData = {
            'page_link': 'dashboard',
            'sub_link': 'dashboard',
            'admin_console': 'MAIN_ADMIN',
            'currentMenu': menu_data  # ← Pass the FULL dict here
        }

        return sendResponseScreen(request, subdomain, 'mainadmin/dashboard.html', pageData)
     
class MainAdminAccountsView(LoginRequiredMixin, View):
    login_url = '/mainadmin/'

    def get(self, request, subdomain=None):
        
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'

        pageData = {
            'page_link': 'security',
            'sub_link': 'accounts',
            'admin_console': 'MAIN_ADMIN',
            'currentMenu': menu_data  # ← Pass the FULL dict here
        }

        return sendResponseScreen(request, subdomain, 'mainadmin/accounts.html', pageData)

class CustomPublicLoginView(LoginView):
    template_name = "mainadmin/login.html"

    def _is_local_host(self, host):
        host_without_port = (host or '').split(':')[0].lower()
        return (
            host_without_port in {'localhost', '127.0.0.1', '0.0.0.0'}
            or host_without_port.endswith('.localhost')
            or host_without_port.endswith('.nip.io')
        )

    def _is_bare_local_host(self, host):
        host_without_port = (host or '').split(':')[0].lower()
        return host_without_port in {'localhost', '127.0.0.1', '0.0.0.0'}

    def get_success_url(self):
        user = self.request.user
       
        
        # Safety check (shouldn't happen in normal flow)
        if not user.is_authenticated:
            return '/mainadmin/'
        
        # Superusers / staff: redirect to central Django admin (public schema)
        if user.is_superuser or user.is_staff:
            return '/mainadmin/dashboard/'

        # Regular tenant users: get their accessible client tenants
        # Correct relationship: User has ManyToMany to Tenant via 'tenants'
        client_tenants = user.tenants.all().exclude(schema_name=settings.PUBLIC_SCHEMA_NAME or 'public')

        if not client_tenants.exists():
            # User has no access to any client tenant
            return '/mainadmin/'  # or '/no-tenant-access/'

        # If user belongs to multiple tenants → go to tenant selector page
        if client_tenants.count() > 1:
            return '/choose-tenant/'  # You'll create this view later

        # Single tenant: redirect directly to their dashboard on subdomain
        tenant = client_tenants.first()

        # Single tenant: redirect directly to their dashboard on subdomain
        tenant = client_tenants.first()

        request_host = self.request.get_host()
        if self._is_local_host(request_host):
            if self._is_bare_local_host(request_host):
                base_domain = getattr(settings, 'BASE_DOMAIN', request_host)
                return f"{self.request.scheme}://{tenant.schema_name}.{base_domain}/clientadmin/dashboard/"

            return f"{self.request.scheme}://{request_host}/clientadmin/dashboard/"

        # Use the configured BASE_DOMAIN from settings (e.g., '127.0.0.1.nip.io:8001' or 'skelite.in')
        base_domain = getattr(settings, 'BASE_DOMAIN', request_host)
        
        # Ensure scheme is correct for production vs local
        scheme = 'https' if ('skelite.in' in base_domain or 'evomomentsframe.in' in base_domain) else self.request.scheme

        dashboard_url = f"{scheme}://{tenant.schema_name}.{base_domain}/clientadmin/dashboard/"
        return dashboard_url

    def dispatch(self, request, *args, **kwargs):
        """
        If user is already authenticated and visits /mainadmin/,
        redirect them immediately to their appropriate place.
        """
        if request.user.is_authenticated:
            return HttpResponseRedirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)
         
class centralLoginAPIViewController(APIView):
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = centralLoginServices()
    
    permission_classes = [AllowAny]
    
    def get(self, request, subRoute):
        if subRoute =='get-profile-details':
            return self.service.get_profile_details(request)
        # Optional: render API docs or health check
        return Response({
            "status": "success",
            "message": "Client Admin API is running",
            "available_endpoints": ["login", "clientAdminUsers"]
        })

    def post(self, request, subRoute):
        try:
            if subRoute == 'login':
                return self.service.login(request)
            elif subRoute =='send-login-notification':
                return self.service.send_login_web_notificaton(request)
            elif subRoute == 'logout':
                return self.service.logout(request)
            elif subRoute == 'register':
                return self.service.register(request)
            elif subRoute == 'clientAdminUsers':
                return self.service.client_admin_users_tabledata(request)

            else:
                return Response({
                    "status": "error",
                    "message": f"Unknown subroute: {subRoute}"
                }, status=status.HTTP_404_NOT_FOUND)

        except Exception as err:
            logger.error(f"Client Admin API Error [{subRoute}]: {str(err)}", exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def patch(self, request, subRoute):
        try:
            if subRoute == 'changePassword':
                return self.service.changePassword(request)
            else:
                return Response({
                    "status": "error",
                    "message": f"Unknown subroute: {subRoute}"
                }, status=status.HTTP_404_NOT_FOUND)

        except Exception as err:
            logger.error(f"Client Admin API Error [{subRoute}]: {str(err)}", exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)          

def firebase_messaging_sw(request):
    sw_path = os.path.join(settings.BASE_DIR, 'static', 'firebase-messaging-sw.js')
    if not os.path.exists(sw_path):
        raise Http404("Service worker not found")
    response = FileResponse(open(sw_path, 'rb'), content_type='application/javascript')
    # Industry standard: SW must be served with proper scope headers
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    return response
