# apps/public/views.py  (or wherever you put the login view)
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
logger = logging.getLogger(__name__)
from rest_framework.permissions import AllowAny
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.csrf import csrf_exempt
from .websiteauthentication.authentication import TenantSignupJWTAuthentication
from .websiteauthentication.permissions import IsTenantSignupAuthenticated

def landing(request, subdomain=None):
    return render(request, "website/landing.html")

@csrf_exempt
def email_verify(request, subdomain=None):
    return render(request, "website/email-verify.html")

def signup(request, subdomain=None):
    return render(request, "website/signup.html")

def package_selection(request, subdomain=None):
    return render(request, "website/package-selection.html")
@csrf_exempt
def payment_gateway(request, subdomain=None):
    return render(request, "website/payment-gateway.html")

def payment_process(request, subdomain=None):
    return render(request, "website/payment-process.html")

def sucess(request, subdomain=None):
    return render(request, "website/sucess.html")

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

class PackageView(LoginRequiredMixin, View):
    
    login_url = '/mainadmin/'

    def get(self, request, subdomain=None):
        
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        features = Utility().get_features()
        pageData = {
            'page_link': 'masterentry',
            'sub_link': 'packages',
            'admin_console': 'MAIN_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'features':features
        }

        return sendResponseScreen(request, subdomain, 'mainadmin/packages.html', pageData)

class TenantSignUpLeadsView(LoginRequiredMixin, View):
    
    login_url = '/mainadmin/'

    def get(self, request, subdomain=None):
        
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        packages = Utility().get_packages()
        
        pageData = {
            'page_link': 'signupleads',
            'sub_link': 'signupleads',
            'admin_console': 'MAIN_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'packages':packages
        }

        return sendResponseScreen(request, subdomain, 'mainadmin/signup_leads.html', pageData)

class packageAPIViewController(APIView):
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = packagesServices()
    
    # permission_classes = [AllowAny]
    # authentication_classes = []
    
    def get(self, request, subRoute):
        try:
            pass
        except Exception as err:
            logger.error(f"Get Packages web API Error [{subRoute}]: {str(err)}", exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    def post(self, request, subRoute):
        try:
            if subRoute =='add-package':
                return self.service.add_package(request)
            
            elif subRoute =='packages-table-data':
                return self.service.package_tabledata(request)
            
            elif subRoute =='tanent-signup-table-data':
                return self.service.tanent_signup_tabledata(request)
            
            elif subRoute =='tanent-signup-leads-table-data':
                return self.service.tanent_signup_leads_tabledata(request)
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
    
    def put(self, request, subRoute):
        try:
            if subRoute =='add-package':
                return self.service.update_package(request)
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
            if subRoute =='change-package-status':
                return self.service.change_package_status(request)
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
            
    def delete(self, request, subRoute):
        try:
            if subRoute =='change-package-status':
                return self.service.change_package_status(request)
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

class frontEndpackageAPIViewController(APIView):
    authentication_classes = [TenantSignupJWTAuthentication]
    permission_classes = [IsTenantSignupAuthenticated]
    
    PUBLIC_ROUTES = {
        "tenant-signup",
        "tenant-email-check",
        "send-otp",
        "verify-otp",
        "webhook",
        "get-package"
    }

    # 🔥 override DRF auth pipeline
    def get_authenticators(self):
        subRoute = self.kwargs.get("subRoute")
        if subRoute in self.PUBLIC_ROUTES:
            return []
        return [auth() for auth in self.authentication_classes]

    def get_permissions(self):
        subRoute = self.kwargs.get("subRoute")
        if subRoute in self.PUBLIC_ROUTES:
            return []
        return [perm() for perm in self.permission_classes]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = frontEndPackagesServices()
    
    def get(self, request, subRoute):
        try:
            if subRoute =='get-package':
                return self.service.get_package(request)
            
            elif subRoute =='get-subscription-packages':
                return self.service.get_tenent_subscriptions(request)
            
            elif subRoute =='get-active-payment-gateway':
                return self.service.get_active_payment_gateways(request)
            
            elif subRoute =='get-tenant-signup':
                return self.service.get_tenant_signup_details(request)
            
            else:
                return Response({
                    "status": "error",
                    "message": f"Unknown subroute: {subRoute}"
                }, status=status.HTTP_404_NOT_FOUND)
            

        except Exception as err:
            logger.error(f"Get Packages web API Error [{subRoute}]: {str(err)}", exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    def post(self, request, subRoute):
        try:  
            if subRoute =='tenant-signup':
                return self.service.tenant_signup(request)
            
            elif subRoute =='create-payment-order':
                return self.service.create_payment_order(request)
            
            elif subRoute == "webhook":
                return self.service.payment_webhook(request)
            
            elif subRoute == "repurchase":
                return self.service.create_repurchase_order(request)
            
            elif subRoute == 'tenant-email-check':
                return self.service.tenant_email_check(request)
            
            elif subRoute == 'send-otp':
                return self.service.send_otp(request)

            elif subRoute == 'verify-otp':
                return self.service.verify_otp(request)
            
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
    
    def put(self, request, subRoute):
        try:
            if subRoute =='verify-payment':
                return self.service.verify_payment(request)
            
            elif subRoute == "verify-repurchase-payment":
                return self.service.verify_repurchase_payment(request)
            
            elif subRoute == 'update-tenant-signup':  # ← ADD THIS
                return self.service.update_tenant_signup_details(request)
            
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
            if subRoute =='change-package-status':
                return self.service.change_package_status(request)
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
            
    def delete(self, request, subRoute):
        try:
            if subRoute =='change-package-status':
                return self.service.change_package_status(request)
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
                     
class tanentsAPIViewController(APIView):
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = tanentsServices()

    def get(self, request, subRoute):
        if subRoute =='get_tenant_signup_details':
            return self.service.get_tenant_signup_details(request)
        
        return Response({
            "status": "success",
            "message": "Client Admin API is running",
            "available_endpoints": ["login", "clientAdminUsers"]
        })

    def post(self, request, subRoute):
        try:
            if subRoute =='accounts_tabledata':
                return self.service.admin_accounts_tabledata(request)
            
            elif subRoute =='tenant-subscriptions':
                return self.service.admin_tenant_subscriptions_tabledata(request)
                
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
                     
class UpdateTenantLogoView(APIView):
    
    def patch(self, request):
        try:
            # django-tenants auto-connects tenant based on subdomain
            # connection.tenant is always available
            tenant = connection.tenant

            # Validate file
            logo_file = request.FILES.get('logo')
            if not logo_file:
                return Response({
                    'status': False,
                    'message': 'No logo file provided.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Validate file type
            allowed_types = ['image/jpeg', 'image/png', 'image/svg+xml', 'image/webp']
            if logo_file.content_type not in allowed_types:
                return Response({
                    'status': False,
                    'message': 'Invalid file type. Only JPG, PNG, SVG, WEBP allowed.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Validate file size 2MB
            if logo_file.size > 2 * 1024 * 1024:
                return Response({
                    'status': False,
                    'message': 'File size must be less than 2MB.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Delete old logo
            if tenant.logo:
                tenant.logo.delete(save=False)

            # Save new logo
            tenant.logo = logo_file
            tenant.save()

            logo_url = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None

            logger.info(f"Logo updated | tenant={tenant.name} | user={request.user.email}")

            return Response({
                'status': 'success',
                'message': 'Logo updated successfully.',
                'logo_url': logo_url
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"UpdateTenantLogoView error: {str(e)}")
            return Response({
                'status': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
class PaymentAPIViewController(APIView):
    permission_classes = [AllowAny]
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = paymentServices()

    def get(self, request, subRoute):
        if subRoute =='':
            # return self.service.get_tenant_signup_details(request)
            pass
        return Response({
            "status": "success",
            "message": "Invalid subroute",
        })

    def post(self, request, subRoute):
        try:
            if subRoute =='create-order':
                return self.service.create_cashfree_order(request)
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
        
            if subRoute =='verify':
                return self.service.verify_payment(request)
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
   