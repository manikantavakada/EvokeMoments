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
from apps.utility.utility import sendResponseScreen
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from apps.console.services import *
from django.http import HttpResponseRedirect
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
import logging
from django.views.generic import TemplateView
from django.urls import reverse, NoReverseMatch
from django.conf import settings
from django.contrib import messages
from apps.utility.utility import Utility
from apps.tenantsidemenu.services import *
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.authentication import JWTAuthentication
from .models import *
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from datetime import timedelta
from apps.events.authentication import *
from apps.events.permissions import *
from django.core.mail import send_mail
from django.db.models import Q
from .serializers import *
from django.contrib.auth.decorators import login_required
from django_tenants.utils import get_tenant_model, get_public_schema_name
import boto3
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.core.cache import cache
from .models import EventUser, Events, Photos, Faces, UserFaceMappings
from apps.utility.throttles import HighConcurrencyThrottle
from django.utils import timezone
from django.shortcuts import get_object_or_404
from botocore.exceptions import ClientError
from concurrent.futures import ThreadPoolExecutor, as_completed
from apps.utility.utility import Utility
from rest_framework.pagination import PageNumberPagination
from django.db import connection

Tenant = get_tenant_model()
logger = logging.getLogger(__name__)

class EventRegisteredUsersView(LoginRequiredMixin, View):
    
    login_url = '/clientadmin/'
    def get(self, request, subdomain=None):
        
        tenant = connection.tenant
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
        
        pageData = {
            'page_link': 'registeredusers',
            'sub_link': 'registeredusers',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data,
            'tenant_logo':tenant_logo,
            'current_user_email': request.user.email,
            'appVersion':'1.0.0'
        }

        return sendResponseScreen(request, subdomain, 'tenant/registered_users.html', pageData)
  
@login_required(login_url='/clientadmin/')  # Matches dashboard redirect
def events(request, subdomain=None):
    tenant = connection.tenant
    service = SideMenuService()
    
    menu_data = service.get_current_menu(request)  # Dict with 'menuList' and 'hasPermissionForCurrPage'
    tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
    pageData = {
        'page_link': 'events',  # For Events screen
        'sub_link': 'events',
        'admin_console': 'CLIENT_ADMIN',
        'currentMenu': menu_data,  # Full dict for menu/permissions
        'tenant_logo':tenant_logo,
        'current_user_email': request.user.email,
        'appVersion':'1.0.0'
    }

    return sendResponseScreen(request, subdomain, 'tenant/events.html', pageData)

@login_required(login_url='/clientadmin/')  # Matches dashboard redirect
def photos(request, subdomain=None):
    tenant = connection.tenant
    
    service = SideMenuService()
    menu_data = service.get_current_menu(request)  # Dict with 'menuList' and 'hasPermissionForCurrPage'
    tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
    pageData = {
        'page_link': 'photos',  # For Photos screen
        'sub_link': 'photos',
        'admin_console': 'CLIENT_ADMIN',
        'currentMenu': menu_data,  # Full dict for menu/permissions
        'tenant_logo':tenant_logo,
        'current_user_email': request.user.email,
        'appVersion':'1.0.0'
    }

    return sendResponseScreen(request, subdomain, 'tenant/photos.html', pageData)

@login_required(login_url='/clientadmin/')  # Matches dashboard redirect
def photos_categories(request, subdomain=None):
    tenant = connection.tenant
    service = SideMenuService()
    menu_data = service.get_current_menu(request)  # Dict with 'menuList' and 'hasPermissionForCurrPage'
    tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
    pageData = {
        'page_link': 'master_entry',  # For Photo Categories screen
        'sub_link': 'photo_categories',
        'admin_console': 'CLIENT_ADMIN',
        'currentMenu': menu_data,  # Full dict for menu/permissions
        'tenant_logo':tenant_logo,
        'current_user_email': request.user.email,
        'appVersion':'1.0.0'
    }

    return sendResponseScreen(request, subdomain, 'tenant/photo_categories.html', pageData)

def attendee(request, subdomain=None):
    return render(request, "tenant/attendee/base.html")

def updateProfile(request, subdomain=None):
    return render(request, "public/update_profile.html")

def about(request, subdomain=None):
    return render(request, "public/about.html")

def photos_pending(request, subdomain=None):
    return render(request, "public/photos_pending.html")

def attendee_events(request, subdomain=None):
    return render(request, "public/events.html")

def attendee_event_photos(request, event_id, subdomain=None):
    
    context = {
        "event_id": event_id
    }
    return render(request, "public/photos.html", context)

# -----------------------------------------------------------------------------------------------------
#  VIEWS(CONTROLLERS)
# -----------------------------------------------------------------------------------------------------

class FaceSearchPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 500
    
class CommonPhotosPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 500

class EventLoginView(TemplateView):
    template_name = "public/event_user_login.html"

    def get(self, request, *args, **kwargs):
        
        if not request.user.is_authenticated:
            # Unauthenticated → show login form
            return super().get(request, *args, **kwargs)

        logger.info(f"Authenticated user {request.user.email} accessed event login page.")

        current_schema = request.tenant.schema_name
        is_public_schema = current_schema == get_public_schema_name()  # usually 'public'

        # Case 1: Global/main admin on public schema
        if is_public_schema and (request.user.is_superuser or request.user.is_staff):
            messages.info(request, "You are logged in as a global administrator.")
            return redirect('mainadmin_dashboard')  # → localhost:8000/mainadmin/dashboard/

        # Case 2: Tenant admin (staff on a tenant schema)
        elif not is_public_schema and request.user.is_staff:
            messages.info(request, "Welcome back, tenant administrator.")
            try:
                return redirect('tenant_dashboard')  # → demo1.lvh.me:8000/clientadmin/dashboard/
            except NoReverseMatch:
                messages.warning(request, "Client admin dashboard URL not configured yet.")
                # Fallback: stay on login page with message
                context = {
                    'already_logged_in': True,
                    'message': f"Welcome, {request.user.get_full_name() or request.user.email}! "
                               "Tenant admin dashboard is not available yet.",
                    'show_logout': True,
                }
                return render(request, self.template_name, context)

        # Case 3: Regular event user (not staff, on tenant schema)
        else:
            try:
                reverse('event_dashboard')
                return redirect('event_dashboard')
            except NoReverseMatch:
                context = {
                    'already_logged_in': True,
                    'message': f"Welcome back, {request.user.get_full_name() or request.user.email}! "
                               "Your event dashboard is not configured yet. Please contact support.",
                    'show_logout': True,
                }
                return render(request, self.template_name, context)

        # Fallback
        return super().get(request, *args, **kwargs)
    
class EventsAPIViewController(APIView):
    permission_classes = [AllowAny]
    
    def __init__(self):
        self.service = EventsServices()
        self.utility = Utility()
        self.log =logging.getLogger(__name__)
        
    def get(self, request, api_version=None , subRoute=None, subdomain =None):
        try:
            pass

        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request, subRoute):
        try:
            if subRoute =='event-user-registration':
                return self.service.event_user_registration(request)
            
            elif subRoute =='event-user-login':
                return self.service.event_user_login(request)
            
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
class EndUserLoginView(APIView):
    
    # permission_classes = [permissions.AllowAny]
    permission_classes = [permissions.AllowAny]
    authentication_classes = []  
    
    def post(self, request):
        
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            return Response({'detail': 'Email and password required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = EventUser.objects.get(email__iexact=email, is_active=True)
            
            if user.check_password(password):
                
                # === FIXED: Generate tokens manually ===
                refresh = RefreshToken()
                refresh["user_id"] = user.id
                refresh["email"] = user.email
                refresh["user_type"] = "enduser"  # Optional: distinguish from staff

                # Optional: Set custom expiration if needed
                refresh.access_token.set_exp(lifetime=timedelta(minutes=15))
                
                # === FULL REDIRECT URL WITH CURRENT TENANT DOMAIN ===
                protocol = 'https' if request.is_secure() else 'http'
                host = request.get_host()  # e.g., demo1.myapp.localhost:8000
                
                if user.user_ref_photo_s3_key:  # This field is set only when photo is uploaded
                    redirect_url = f"{protocol}://{host}/eventuser/attendedevents/"
                else:
                    redirect_url = f"{protocol}://{host}/eventuser/updateProfile/"

                return Response({
                    'status': 'success',
                    'message': 'Registration successful.',
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                    'redirect_url':redirect_url,
                    'user': {
                        'id': user.id,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'phone': user.phone,
                    }
                }, status=status.HTTP_200_OK)
                
            else:
                return Response(
                    {   'status':"error",
                        'message': 'Invalid credentials'
                    }, status=status.HTTP_200_OK)
            
        except EventUser.DoesNotExist:
            # return Response({'detail': 'Invalid credentials'}, status=status.HTTP_200_OK)
            return Response(
                    {   'status':"error",
                        'message': 'Invalid credentials'
                    }, status=status.HTTP_200_OK)

class EndUserRegisterView(APIView):
    """
    Register a new end-user (customer/event participant)
    POST /api/enduser/register/
    {
        "email": "customer@example.com",
        "password": "securepass123",
        "password_confirm": "securepass123",
        "first_name": "John",
        "last_name": "Doe",
        "phone": "+1234567890",
        "address": "123 Main St, City"
    }
    """
    permission_classes = [permissions.AllowAny]  # Anyone can register

    def post(self, request):
        data = request.data
        
        is_allowed, error_message = Utility().check_tenant_user_limit(request)
        
        if not is_allowed:
            return Response({
                "status": "error",
                "message": error_message
            }, status=200)
        
        # Required fields
        email = data.get('email')
        password = data.get('password')
        password_confirm = data.get('password_confirm')

        if not all([email, password, password_confirm]):
            return Response(
                {'detail': 'Email, password, and password_confirm are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if password != password_confirm:
            return Response(
                {
                  'status':"error", 
                  'message': 'Passwords do not match.'
                },status=status.HTTP_400_BAD_REQUEST)

        # Validate email format
        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {   'status':"error", 
                    'message': 'Enter a valid email address.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if email already exists in THIS tenant (schema isolation handles cross-tenant)
        if EventUser.objects.filter(email__iexact=email).exists():
            return Response(
                {   'status':"error", 
                    'message': 'This email is already registered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Optional fields
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        phone = data.get('phone', '').strip()
        address = data.get('address', '').strip()

        # Create the user
        try:
            user = EventUser.objects.create(
                email=email.lower(),
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                address=address,
                is_active=True
            )
            user.set_password(password)  # Properly hashes the password
            user.save()

           # === FIXED: Generate tokens manually ===
            refresh = RefreshToken()
            refresh["user_id"] = user.id
            refresh["email"] = user.email
            refresh["user_type"] = "enduser"  # Optional: distinguish from staff

            # Optional: Set custom expiration if needed
            refresh.access_token.set_exp(lifetime=timedelta(minutes=15))
            
            # === FULL REDIRECT URL WITH CURRENT TENANT DOMAIN ===
            protocol = 'https' if request.is_secure() else 'http'
            host = request.get_host()  # e.g., demo1.myapp.localhost:8000
            
            redirect_url = f"{protocol}://{host}/eventuser/updateProfile/"  # Change to your desired path

            return Response({
                'status':'success',
                'message': 'Registration successfull.',
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'redirect_url':redirect_url,
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'phone': user.phone,
                }
            
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {'detail': 'Registration failed. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EndUserProfileView(APIView):
    authentication_classes = [EndUserJWTAuthentication]  # ← Explicit: Only JWT here
    permission_classes = [IsEndUserAuthenticated]

    def get(self, request):
       
        # request.user is the EventUser instance (from JWT payload)
        user = request.user
        
        return Response({
            'id': user.id,
            'email': user.email,
            'phone': user.phone,
            'address': user.address,
        })

class EndUserLogoutView(APIView):
    """
    Logout end-user by blacklisting the refresh token
    POST /api/enduser/logout/
    {
        "refresh": "your_refresh_token_here"
    }
    """
    
    authentication_classes = [EndUserJWTAuthentication]  # ← Explicit: Only JWT here
    permission_classes = [IsEndUserAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()  # Blacklists the refresh token

            return Response(
                {'detail': 'Logout successful.'},
                status=status.HTTP_200_OK
            )
            
        except TokenError as e:
            return Response(
                {'detail': 'Invalid or already used refresh token.'},
                status=status.HTTP_400_BAD_REQUEST
            )

class PasswordResetRequestView(APIView):
    """
    Request password reset - sends email with reset link
    POST /api/v1/event/password-reset-request/
    { "email": "customer@example.com" }
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        
        email = request.data.get('email')
        
        if not email:
            return Response({'detail': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = EventUser.objects.get(email__iexact=email, is_active=True)
            token = user.generate_reset_token()

            # Build reset URL (use current tenant domain)
            # In production, use your actual domain
            
            reset_url = f"http://{request.get_host()}/api/v1/event/password-reset-confirm/{token}/"

            # Send email
            subject = "Password Reset Request"
            message = f"""
            Hello {user.first_name or 'User'},

            You requested a password reset. Click the link below to reset your password:

            {reset_url}

            This link expires in 1 hour.

            If you didn't request this, please ignore this email.

            Thanks,
            Your Team
            """
            send_mail(
                subject = subject,
                message = message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            return Response({'detail': 'Password reset email sent.'}, status=status.HTTP_200_OK)

        except EventUser.DoesNotExist:
            # Security: Don't reveal if email exists
            return Response({'detail': 'Password reset email sent if account exists.'}, status=status.HTTP_200_OK)

class PasswordResetConfirmView(APIView):
    """
    Confirm new password with token
    POST /api/v1/event/password-reset-confirm/<token>/
    { "password": "newpass123", "password_confirm": "newpass123" }
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request, token):
        password = request.data.get('password')
        password_confirm = request.data.get('password_confirm')

        if not password or not password_confirm:
            return Response({'detail': 'Both passwords are required.'}, status=status.HTTP_400_BAD_REQUEST)

        if password != password_confirm:
            return Response({'detail': 'Passwords do not match.'}, status=status.HTTP_400_BAD_REQUEST)

        if len(password) < 8:
            return Response({'detail': 'Password must be at least 8 characters.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = EventUser.objects.get(reset_token=token)
            if not user.is_reset_token_valid(token):
                return Response({'detail': 'Invalid or expired reset token.'}, status=status.HTTP_400_BAD_REQUEST)

            user.set_password(password)
            user.clear_reset_token()

            # Optional: Auto-login after reset
            refresh = RefreshToken()
            refresh["user_id"] = user.id
            refresh["email"] = user.email

            return Response({
                'detail': 'Password reset successful.',
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)

        except EventUser.DoesNotExist:
            return Response({'detail': 'Invalid or expired reset token.'}, status=status.HTTP_400_BAD_REQUEST)

class EventsAdminAPIViewController(APIView):
    
    def __init__(self):
        self.service = EventsServices()
        self.log = logging.getLogger(__name__)

    def get(self, request, subRoute=None):
        if subRoute == 'events_excel':
            return self.service.events_excel_download(request)
        
        elif subRoute == 'get_event_photos':
            return self.service.get_event_photos(request)
        
        elif subRoute == 'getevents':
                return self.service.get_all_events()
        
        elif subRoute == 'get_event_categories':
            return self.service.get_event_categories(request)
        
        #new
        elif subRoute == "list_event_photos":
            return self.service.list_event_photos(request)
        
        elif subRoute == 'get_event_usage':
            return self.service.get_event_usage(request)
        
        elif subRoute == 'get_storage_usage':
            return self.service.get_storage_usage(request)

        return Response({'detail': 'Invalid subRoute provided.'}, status=status.HTTP_400_BAD_REQUEST)
        
    def post(self, request, subRoute=None):
        try:
            if subRoute == 'events_tabledata':
                return self.service.events_tabledata(request)
            
            elif subRoute == 'add_event':
                return self.service.add_event(request)
            
            elif subRoute == 'update_event':
                return self.service.update_event(request)
            
            #new
            elif subRoute == "presign_event_photos":
                return self.service.presign_event_photos(request)
            
            #new
            elif subRoute == "confirm_event_photos":
                return self.service.confirm_event_photos(request)
            
            #new
            elif subRoute == "download_event_photo":
                return self.service.download_event_photo(request)
            
            elif subRoute == "download_event_photos":
                return self.service.download_event_photos(request)
            
            elif subRoute == 'photo_categories_tabledata':
                return self.service.photo_categories_tabledata(request)

            elif subRoute == 'add_photo_category':
                return self.service.add_photo_category(request)
            
            elif subRoute == "toggle_common_photos":
                return self.service.toggle_common_photos(request)
            
            else:
                return Response(
                        {'error': 'Invalid subroute'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

        except Exception as e:
            self.log.error(f"Exception in EventsAPIViewController: {e}")
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def put(self, request, api_version=None, subRoute=None, subdomain=None):
        try:
            payload = request.data.copy()

            if subRoute == 'update_photo_category':
                return self.service.update_photo_category(request)

            # if subRoute == 'update_even':
            #     return self.service.update_event(request, request.data)

            return Response(
                {'error': 'Invalid subroute'},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def delete(self, request, subRoute):
        try:
            payload = request.data

            if subRoute == "delete_event_photos":
                            return self.service.delete_event_photos(request)
            
            elif subRoute == 'delete_photo_category':
                return self.service.delete_photo_category(request)
            
            elif subRoute == 'delete_event':
                return self.service.delete_event(request)
            
        except Exception as err:
            logger.error('innovation contoller exception: Required fields are empty: %s', 
                        str(err), exc_info=True)

            return Response({'status': ResStatus.error.value, 
                            'message': 'innovation contoller error ' + str(err)}, 
                            status=status.HTTP_400_BAD_REQUEST)
        
class EventsAPIViewController(APIView):
    
    authentication_classes = [EndUserJWTAuthentication]  # ← Explicit: Only JWT here
    permission_classes = [IsEndUserAuthenticated]
    
    def __init__(self):
        self.service = EventsServices()
        self.log = logging.getLogger(__name__)

    def get(self, request, subRoute=None):
        if subRoute == 'profile_user':
            return self.service.profile_user(request)
        
        elif subRoute == 'event_details':
            return self.service.event_details(request)

        return Response({'detail': 'Invalid subRoute provided.'}, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request, subRoute=None):
        try:
            if subRoute == 'events_tabledata':
                return self.service.events_tabledata(request)

            elif subRoute == 'add_user_face':
                return self.service.add_user_with_face(request)
            
            elif subRoute == 'index_event_faces':
                return self.service.index_event_faces(request)
            
            elif subRoute == 'search_user_faces':
                return self.service.search_user_faces(request)
            
            elif subRoute =='create_tag_along_with_photos':
                return self.service.create_tag_along_with_photos(request)

            # elif subRoute == "download_photo":
            #     return self.service.download_photo(request)

            return Response(
                {'error': 'Invalid subroute'},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            self.log.error(f"Exception in EventsAPIViewController: {e}")
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def put(self, request, api_version=None, subRoute=None, subdomain=None):
        try:
            payload = request.data.copy()

            if subRoute == 'update_event':
                return self.service.update_event(request, request.data)
            
            elif subRoute == "update_user":
                return self.service.update_user(request)
            
            elif subRoute == 'update_tag_photos':
                return self.service.update_tag_photos(request)

            return Response(
                {'error': 'Invalid subroute'},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def delete(self, request, api_version=None, subRoute=None, subdomain=None):
        try:
            if subRoute == 'delete_tag':
                return self.service.delete_tag(request)
            
            else: 
                return Response(
                    {'error': 'Invalid subroute'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class EventsPhotoShareView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, photo_id: str | None = None):

        if not photo_id:
            return JsonResponse(
                {"status": "error", "message": "Invalid link"},
                status=400
            )

        try:
            # Fast PK lookup
            photo = get_object_or_404(Photos, phot_id=photo_id)

            # S3 key
            s3_key = photo.phot_s3_key

            # Get file from S3
            s3_response = s3_client.get_object(
                Bucket=settings.AWS_S3_BUCKET_NAME,
                Key=s3_key
            )

            # Stream response
            response = FileResponse(
                s3_response['Body'].iter_chunks(chunk_size=8192),
                content_type=s3_response.get('ContentType') or 'image/jpeg'
            )

            # Simple inline display
            response['Content-Disposition'] = f'inline; filename="photo-{photo_id}.jpg"'

            return response

        except Http404:
            raise

        except ClientError as e:
            error_code = e.response['Error']['Code']

            if error_code in ('NoSuchKey', '404'):
                raise Http404("Photo not found")

            return JsonResponse(
                {"status": "error", "message": "Unable to load photo"},
                status=500
            )

        except Exception:
            return JsonResponse(
                {"status": "error", "message": "Server error"},
                status=500
            )


class EventsRegisteredUsersAPIViewController(APIView):
    
    def __init__(self):
        self.service = RegisteredEventUserservices()
        self.utility = Utility()
        self.log =logging.getLogger(__name__)
        
    def get(self, request, api_version=None , subRoute=None, subdomain =None):
        try:
            pass

        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request, subRoute):
        try:
           
            if subRoute =='table-data':
                return self.service.registered_event_users_table_data(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
            
    def patch(self, request, subRoute):
        try:
            if subRoute =='change-registereduser-status':
                return self.service.change_registereduser_status(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)

# -----------------------------------------------------------------------------------------------------
# GOOGLE AUTH INTEGRATION VIEWS
# -----------------------------------------------------------------------------------------------------

class GoogleLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        client_id = settings.GOOGLE_CLIENT_ID
        redirect_uri = request.build_absolute_uri(reverse('google_callback'))
        scope = 'profile email'
        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth?"
            f"client_id={client_id}&response_type=code&redirect_uri={redirect_uri}"
            f"&scope={scope}&access_type=offline"
        )
        return redirect(auth_url)

class GoogleCallbackView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        
        code = request.GET.get('code')
        if not code:
            return Response({'error': 'No code provided'}, status=status.HTTP_400_BAD_REQUEST)

        # Exchange code for access token
        client_id = settings.GOOGLE_CLIENT_ID
        client_secret = settings.GOOGLE_CLIENT_SECRET
        redirect_uri = request.build_absolute_uri(reverse('google_callback'))
        token_url = 'https://oauth2.googleapis.com/token'
        data = {
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }
        token_response = requests.post(token_url, data=data)
        if token_response.status_code != 200:
            return Response({'error': 'Failed to get tokens'}, status=status.HTTP_400_BAD_REQUEST)
        tokens = token_response.json()
        access_token = tokens.get('access_token')

        # Fetch user info
        userinfo_url = 'https://www.googleapis.com/oauth2/v1/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        user_response = requests.get(userinfo_url, headers=headers)
        if user_response.status_code != 200:
            return Response({'error': 'Failed to get user info'}, status=status.HTTP_400_BAD_REQUEST)
        user_data = user_response.json()

        email = user_data.get('email')
        if not email:
            return Response({'error': 'No email provided'}, status=status.HTTP_400_BAD_REQUEST)

        # Validate email
        try:
            validate_email(email)
        except ValidationError:
            return Response({'error': 'Invalid email from Google'}, status=status.HTTP_400_BAD_REQUEST)

        first_name = user_data.get('given_name', '')
        last_name = user_data.get('family_name', '')
        phone = ''  # Google doesn't provide phone by default; add scope 'https://www.googleapis.com/auth/user.phonenumbers.read' if needed
        address = ''  # Not provided by Google

        # Check if EventUser exists in CURRENT TENANT (schema isolation handles this)
        try:
            user = EventUser.objects.get(email__iexact=email)
            is_new_user = False
            message = 'Welcome back!'
            # Existing user: Just log in (no password check needed for Google)
        except EventUser.DoesNotExist:
            
            is_allowed, error_message = Utility().check_tenant_user_limit(request)
            
            if not is_allowed:
                
                result = {
                    "status": "error",
                    "message": error_message,
                    "redirect_url": f"{protocol}://{host}/eventuser/login/"
                }

                return render(request, "public/google_callback.html", {"result": result})
                
            
            # New user: Create EventUser (account creation happens here)
            if EventUser.objects.filter(email__iexact=email).exists():  # Double-check for race conditions
                return Response({'error': 'This email is already registered.'}, status=status.HTTP_400_BAD_REQUEST)
            user = EventUser.objects.create(
                email=email.lower(),
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                address=address,
                is_active=True
            )
            # user.set_unusable_password()  # No password for Google-created users (they can reset if needed)
            user.save()
            
            is_new_user = True
            message = 'Account created successfully! Welcome!'

        # Generate JWT tokens (matches your existing views)
        refresh = RefreshToken()
        refresh["user_id"] = user.id
        refresh["email"] = user.email
        refresh["user_type"] = "enduser"
        refresh.access_token.set_exp(lifetime=timedelta(minutes=15))

        # Build redirect URL (tenant-aware)
        protocol = 'https' if request.is_secure() else 'http'
        host = request.get_host()
        
        if user.user_ref_photo_s3_key:  # This field is set only when photo is uploaded
            redirect_url = f"{protocol}://{host}/eventuser/attendedevents/"
        else:
            redirect_url = f"{protocol}://{host}/eventuser/updateProfile/"
            
        result = {
            'status': 'success',
            'message': message ,  # Note: was_created isn't real; use your logic
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'redirect_url': redirect_url,
            'user': {
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'phone': user.phone,
            }
        }

        # Render callback template to run JS (sets session and redirects)
        return render(request, 'public/google_callback.html', {'result': result})

# -----------------------------------------------------------------------------------------------------
# OUTLOOK AUTH INTEGRATION VIEWS
# -----------------------------------------------------------------------------------------------------
class OutlookLoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        client_id = settings.MICROSOFT_CLIENT_ID
        redirect_uri = request.build_absolute_uri(reverse('outlook_callback'))
        scope = 'openid profile email User.Read offline_access'   # space separated
        auth_url = (
            f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?"
            f"client_id={client_id}"
            f"&response_type=code"
            f"&redirect_uri={redirect_uri}"
            f"&response_mode=query"
            f"&scope={scope}"
            f"&state=12345"               # optional CSRF-like value – improve later
        )
        return redirect(auth_url)

class OutlookCallbackView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        code = request.GET.get('code')
        if not code:
            return Response({'error': 'No code provided'}, status=status.HTTP_400_BAD_REQUEST)

        # Exchange code for tokens
        client_id = settings.MICROSOFT_CLIENT_ID
        client_secret = settings.MICROSOFT_CLIENT_SECRET
        redirect_uri = request.build_absolute_uri(reverse('outlook_callback'))

        token_url = 'https://login.microsoftonline.com/common/oauth2/v2.0/token'
        data = {
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code',
            'scope': 'openid profile email User.Read offline_access'
        }

        token_response = requests.post(token_url, data=data)
        if token_response.status_code != 200:
            return Response({
                'error': 'Failed to get tokens',
                'details': token_response.text
            }, status=status.HTTP_400_BAD_REQUEST)

        tokens = token_response.json()
        access_token = tokens.get('access_token')
        # id_token = tokens.get('id_token')     # you can decode it if needed

        if not access_token:
            return Response({'error': 'No access token received'}, status=status.HTTP_400_BAD_REQUEST)

        # Option A: Use /me endpoint (Microsoft Graph – most reliable)
        userinfo_url = 'https://graph.microsoft.com/v1.0/me'
        headers = {'Authorization': f'Bearer {access_token}'}
        user_response = requests.get(userinfo_url, headers=headers)

        if user_response.status_code != 200:
            # Option B: fallback to OIDC UserInfo (sometimes returns less fields)
            userinfo_url = 'https://graph.microsoft.com/oidc/userinfo'
            user_response = requests.get(userinfo_url, headers=headers)

        if user_response.status_code != 200:
            return Response({
                'error': 'Failed to get user info',
                'status': user_response.status_code,
                'details': user_response.text
            }, status=status.HTTP_400_BAD_REQUEST)

        user_data = user_response.json()

        email = user_data.get('mail') or user_data.get('userPrincipalName') or user_data.get('email')
        if not email:
            return Response({'error': 'No email provided by Microsoft'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_email(email)
        except ValidationError:
            return Response({'error': 'Invalid email from Microsoft'}, status=status.HTTP_400_BAD_REQUEST)

        first_name = user_data.get('givenName', '')
        last_name = user_data.get('surname', '')
        display_name = user_data.get('displayName', '')

        # Optional: combine if first/last are empty
        if not first_name and display_name:
            parts = display_name.split(' ', 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ''

        phone = ''      # not returned by default (needs extra scope/permission)
        address = ''

        # ── User creation / login logic (same as Google) ──
        try:
            user = EventUser.objects.get(email__iexact=email)
            is_new_user = False
            message = 'Welcome back!'
        except EventUser.DoesNotExist:
            is_allowed, error_message = Utility().check_tenant_user_limit(request)
            if not is_allowed:
                result = {
                    "status": "error",
                    "message": error_message,
                    "redirect_url": f"{protocol}://{host}/eventuser/login/"
                }
                return render(request, "public/google_callback.html", {"result": result})
                
            if EventUser.objects.filter(email__iexact=email).exists():
                return Response({'error': 'This email is already registered.'}, status=status.HTTP_400_BAD_REQUEST)

            user = EventUser.objects.create(
                email=email.lower(),
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                address=address,
                is_active=True
            )
            # user.set_unusable_password()
            user.save()

            is_new_user = True
            message = 'Account created successfully! Welcome!'

        # JWT tokens – same as your Google flow
        refresh = RefreshToken()
        refresh["user_id"] = user.id
        refresh["email"] = user.email
        refresh["user_type"] = "enduser"
        refresh.access_token.set_exp(lifetime=timedelta(minutes=15))

        protocol = 'https' if request.is_secure() else 'http'
        host = request.get_host()

        if user.user_ref_photo_s3_key:
            redirect_url = f"{protocol}://{host}/eventuser/attendedevents/"
        else:
            redirect_url = f"{protocol}://{host}/eventuser/updateProfile/"

        result = {
            'status': 'success',
            'message': message,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'redirect_url': redirect_url,
            'user': {
                'id': user.id,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'phone': user.phone,
            }
        }

        return render(request, 'public/google_callback.html', {'result': result})

# -----------------------------------------------------------------------------------------------------
# AWS SEARCH API
# -----------------------------------------------------------------------------------------------------
rekognition = boto3.client('rekognition', region_name=getattr(settings, 'AWS_REGION', 'us-east-1'))

# class SearchUserPhotosAPIView(APIView):
#     """
#     API to search all photos in an event where the authenticated user appears.
#     Uses user's stored reference selfie to search in Rekognition collection.
#     Returns list of matching event photos with bounding box and confidence.
#     """
    
#     authentication_classes = [EndUserJWTAuthentication]
#     permission_classes = [IsEndUserAuthenticated]
#     # throttle_classes = [HighConcurrencyThrottle]
    
#     @swagger_auto_schema(
#         manual_parameters=[
#             openapi.Parameter('event_id', openapi.IN_PATH, type=openapi.TYPE_INTEGER,
#                               description="Event primary key (evnt_id)"),
#         ],
#         responses={
#             200: openapi.Response('Success', schema=openapi.Schema(
#                 type=openapi.TYPE_OBJECT,
#                 properties={
#                     'event_id': openapi.Schema(type=openapi.TYPE_INTEGER),
#                     'event_name': openapi.Schema(type=openapi.TYPE_STRING),
#                     'total_matches': openapi.Schema(type=openapi.TYPE_INTEGER),
#                     'matches': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(
#                         type=openapi.TYPE_OBJECT,
#                         properties={
#                             'photo_s3_key': openapi.Schema(type=openapi.TYPE_STRING),
#                             'photo_url': openapi.Schema(type=openapi.TYPE_STRING, description="Presigned URL (valid 1 hour)"),
#                             'original_filename': openapi.Schema(type=openapi.TYPE_STRING),
#                             'similarity': openapi.Schema(type=openapi.TYPE_NUMBER, format='float'),
#                             'bounding_box': openapi.Schema(type=openapi.TYPE_OBJECT,
#                                 properties={
#                                     'left': openapi.Schema(type=openapi.TYPE_NUMBER),
#                                     'top': openapi.Schema(type=openapi.TYPE_NUMBER),
#                                     'width': openapi.Schema(type=openapi.TYPE_NUMBER),
#                                     'height': openapi.Schema(type=openapi.TYPE_NUMBER),
#                                 }
#                             ),
#                             'detected_at': openapi.Schema(type=openapi.TYPE_STRING, format='date-time'),
#                         }
#                     )),
#                     'searched_at': openapi.Schema(type=openapi.TYPE_STRING, format='date-time'),
#                 }
#             )),
#             400: "Bad request (missing ref photo, consent, etc.)",
#             403: "Event ended or photo access disabled",
#             404: "Event not found",
#             429: "Too Many Requests",
#         }
#     )
    
#     def get(self, request, event_id):
#         try:
#             tanent = Utility().get_tenant_from_subdomain(request)  
            
#             now = timezone.now()
#             try:
#                 event = Events.objects.get(evnt_id=event_id)
#             except Events.DoesNotExist:
#                 return Response({"status": "error", "message": "Event not found"}, 
#                                status=status.HTTP_404_NOT_FOUND)

#             # Photo access control (unchanged)
#             # if event.photo_access_start or event.photo_access_end:
#             if not event.photo_access_enabled:
#                 return Response({
#                     "error": "error",
#                     "message": "The event organizers have not enabled photo search yet...",
#                     "type": "NEBL"
#                 }, status=status.HTTP_403_FORBIDDEN)

#             if event.photo_access_end and now > event.photo_access_end:
#                 return Response({
#                     "error": "Photo access has ended",
#                     "message": "This event has concluded...",
#                     "type": "EEND"
#                 }, status=status.HTTP_403_FORBIDDEN)

#             user = request.user

#             # Cache key (unchanged)
#             cache_key = f"search_user_photos_t{request.tenant.schema_name}_u{user.id}_e{event.evnt_id}_ref{user.user_reko_face_id or 'none'}"
#             cached = cache.get(cache_key)
#             # if cached:
#             #     return Response(cached, status=status.HTTP_200_OK)

#             # User checks (unchanged)
#             if not user.user_ref_photo_s3_key:
#                 return Response({"error": "No reference photo uploaded..."}, 
#                                status=status.HTTP_400_BAD_REQUEST)

#             if not user.user_consent_given_at:
#                 return Response({"error": "Face recognition consent not given."}, 
#                                status=status.HTTP_400_BAD_REQUEST)

#             # Rekognition search (unchanged)
#             # collection_id = f"tenant_apdts_faces"  # ← consider making configurable per tenant/event
#             tanent_id = Utility().get_tenant_from_subdomain(request)   
            
#             collection_id = f"{tanent_id}_event_{event_id}"

#             try:
#                 rek_response = rekognition.search_faces_by_image(
#                     CollectionId=collection_id,
#                     Image={'S3Object': {'Bucket': settings.AWS_S3_BUCKET_NAME, 'Name': user.user_ref_photo_s3_key}},
#                     FaceMatchThreshold=85.0,
#                     # MaxFaces=100
#                 )
#             except rekognition.exceptions.InvalidParameterException:
#                 return Response({"error": "Invalid image or collection not ready"}, status=400)
#             except rekognition.exceptions.ResourceNotFoundException:
#                 return Response({"error": "Event collection not found..."}, status=400)
#             except Exception as e:
#                 logger.error(f"Rekognition failed: {e}")
#                 return Response({"error": "Face search failed..."}, status=500)

#             matches = rek_response.get('FaceMatches', [])

#             if not matches:
#                 empty_data = {
#                     "event_id": event.evnt_id,
#                     "event_name": event.evnt_name,
#                     "total_matches": 0,
#                     "matches": [],
#                     "searched_at": now.isoformat()
#                 }
#                 cache.set(cache_key, empty_data, 300)
#                 return Response(empty_data)

#             reko_face_ids = [m['Face']['FaceId'] for m in matches]
            
#             tag_name = request.query_params.get("tag_name")
#             closeup_only = request.query_params.get("closeup")
#             categorie = request.query_params.get("categorie")
#             from_date = request.query_params.get("from_date")
#             to_date = request.query_params.get("to_date")
            
            
#             photo_date_filter = Q()
            
#             faces_qs = Faces.objects.select_related('face_phot_id').filter(
#                 face_reko_id__in=reko_face_ids
#             )
        
#             if tag_name:
#                 faces_qs = faces_qs.filter(
#                     face_phot_id__photo_tag_mappings__phtg_tag__etag_evnt=event,
#                     face_phot_id__photo_tag_mappings__phtg_tag__etag_name__icontains=tag_name
#                 )
                
#             if closeup_only =='YES':
#                 from django.db.models import F, ExpressionWrapper, FloatField
                
#                 faces_qs = faces_qs.annotate(
#                     face_area=ExpressionWrapper(
#                         F('face_bbox_width') * F('face_bbox_height'),
#                         output_field=FloatField()
#                     )
#                 ).filter(
#                     face_area__gt=0.001  # adjust threshold: 18–25% is common for "closeup"
#                 )
            
#             if from_date:
#                 photo_date_filter &= Q(face_phot_id__phot_create_at__date__gte=from_date)
                
#             if to_date:
#                 photo_date_filter &= Q(face_phot_id__phot_create_at__date__lte=to_date)
                
#             if categorie: 
#                 faces_qs = faces_qs.filter(face_phot_id__phot_category__pcat_id=categorie)
            
#             if photo_date_filter:
#                 faces_qs = faces_qs.filter(photo_date_filter)
                
            
#             faces_qs = faces_qs.prefetch_related(
#                 Prefetch(
#                     'face_phot_id__photo_tag_mappings',
#                     queryset=PhotoTagMappings.objects.select_related('phtg_tag'),
#                     to_attr='prefetched_tags'
#                 )
#             ).distinct().only(
#                 'face_reko_id',
#                 'face_bbox_left', 'face_bbox_top',
#                 'face_bbox_width', 'face_bbox_height',
#                 'face_detected_at',
#                 'face_phot_id__phot_s3_key',
#                 'face_phot_id__phot_orig_filename',
#                 'face_phot_id__phot_category__pcat_name'
#             )
            
            
#             # faces_qs = (
#             #     faces_qs
#             #     .select_related(
#             #         'face_phot_id',
#             #         'face_phot_id__phot_category'
#             #     )
#             #     .prefetch_related(
#             #         Prefetch(
#             #             'face_phot_id__photo_tag_mappings',
#             #             queryset=PhotoTagMappings.objects.select_related('phtg_tag'),
#             #             to_attr='prefetched_tags'
#             #         )
#             #     )
#             #     .only(
#             #         'face_reko_id',
#             #         'face_bbox_left', 'face_bbox_top',
#             #         'face_bbox_width', 'face_bbox_height',
#             #         'face_detected_at',
#             #         'face_phot_id__phot_s3_key',
#             #         'face_phot_id__phot_orig_filename',
#             #         'face_phot_id__phot_category__pcat_name'
#             #     )
#             #     .distinct()
#             # )
            
#             faces_by_reko = {f.face_reko_id: f for f in faces_qs}

#             # Prepare results
#             results = []
#             mappings_to_create = []
#             photo_keys = []

#             s3_client = boto3.client('s3', region_name=settings.AWS_REGION)

#             for match in matches:
#                 reko_id = match['Face']['FaceId']
#                 similarity = match['Similarity']

#                 face = faces_by_reko.get(reko_id)
#                 if not face:
#                     logger.warning(f"Orphaned face {reko_id} for user {user.id} event {event.evnt_id}")
#                     continue

#                 photo = face.face_phot_id
                
#                 orig_name = photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1]

#                 # Attach prefetched tags directly to the photo object (for serializer)
#                 photo.prefetched_tags = face.face_phot_id.prefetched_tags
                
#                 photo_category = photo.phot_category.pcat_name if photo.phot_category else None
#                 photo_category_id = photo.phot_category.pcat_id if photo.phot_category else None
                
#                 item = {
#                     "phot_id": photo.phot_id,
#                     "photo_s3_key": photo.phot_s3_key,
#                     "photo_url": None,
#                     "original_filename": orig_name,
#                     "similarity": round(similarity, 2),
#                     "bounding_box": {
#                         "left": face.face_bbox_left,
#                         "top": face.face_bbox_top,
#                         "width": face.face_bbox_width,
#                         "height": face.face_bbox_height,
#                     },
#                     "tags": [
#                             {
#                                 "tag_id": m.phtg_tag.etag_id,
#                                 "tag_name": m.phtg_tag.etag_name
#                             }
#                             for m in getattr(photo, 'prefetched_tags', [])
#                         ],
#                     "photo_category_id":photo_category_id,
#                     "photo_category": photo_category, 
#                     "detected_at": face.face_detected_at.isoformat(),
#                 }

#                 results.append(item)
#                 photo_keys.append(photo.phot_s3_key)

#                 mappings_to_create.append(
#                     UserFaceMappings(
#                         ufmp_user_id=user,
#                         ufmp_face_id=face,
#                         ufmp_source='search_api',
#                         ufmp_confidence=similarity
#                     )
#                 )

#             # Parallel presigned URLs (unchanged)
#             def generate_presigned_url(key):
#                 try:
#                     return s3_client.generate_presigned_url(
#                         'get_object',
#                         Params={
#                             'Bucket': settings.AWS_S3_BUCKET_NAME,
#                             'Key': key,
#                             'ResponseContentDisposition': 'attachment',
#                             'ResponseContentType': 'image/jpeg',
#                         },
#                         ExpiresIn=3600
#                     )
#                 except Exception as e:
#                     logger.error(f"Presigned URL failed for {key}: {e}")
#                     return ""

#             with ThreadPoolExecutor(max_workers=20) as executor:
#                 futures = {executor.submit(generate_presigned_url, k): i for i, k in enumerate(photo_keys)}
#                 for future in as_completed(futures):
#                     idx = futures[future]
#                     results[idx]["photo_url"] = future.result() or ""

#             # Bulk create mappings
#             if mappings_to_create:
#                 UserFaceMappings.objects.bulk_create(mappings_to_create, ignore_conflicts=True)

#             # Final data
#             response_data = {
#                 "event_id": event.evnt_id,
#                 "event_name": event.evnt_name,
#                 "total_matches": len(results),
#                 "matches": results,
#                 "searched_at": now.isoformat()
#             }

#             # Cache
#             cache.set(cache_key, response_data, 300)

#             return Response(response_data)

#         except Exception as ex:
#             logger.exception("SearchUserPhotosAPIView error")
#             return Response({
#                 "status": "error",
#                 "message": "Unable to get matched photos",
#                 "devMsg": str(ex) if settings.DEBUG else None
#             }, status=500)

class SearchUserPhotosAPIView(APIView):
    """
    API to search all photos in an event where the authenticated user appears.
    Uses user's stored reference selfie to search in Rekognition collection.
    Returns list of matching event photos with bounding box and confidence.
    """
    
    authentication_classes = [EndUserJWTAuthentication]
    permission_classes = [IsEndUserAuthenticated]
    # throttle_classes = [HighConcurrencyThrottle]
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('event_id', openapi.IN_PATH, type=openapi.TYPE_INTEGER,
                              description="Event primary key (evnt_id)"),
        ],
        responses={
            200: openapi.Response('Success', schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'event_id': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'event_name': openapi.Schema(type=openapi.TYPE_STRING),
                    'total_matches': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'matches': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            'photo_s3_key': openapi.Schema(type=openapi.TYPE_STRING),
                            'photo_url': openapi.Schema(type=openapi.TYPE_STRING, description="Presigned URL (valid 1 hour)"),
                            'original_filename': openapi.Schema(type=openapi.TYPE_STRING),
                            'similarity': openapi.Schema(type=openapi.TYPE_NUMBER, format='float'),
                            'bounding_box': openapi.Schema(type=openapi.TYPE_OBJECT,
                                properties={
                                    'left': openapi.Schema(type=openapi.TYPE_NUMBER),
                                    'top': openapi.Schema(type=openapi.TYPE_NUMBER),
                                    'width': openapi.Schema(type=openapi.TYPE_NUMBER),
                                    'height': openapi.Schema(type=openapi.TYPE_NUMBER),
                                }
                            ),
                            'detected_at': openapi.Schema(type=openapi.TYPE_STRING, format='date-time'),
                        }
                    )),
                    'searched_at': openapi.Schema(type=openapi.TYPE_STRING, format='date-time'),
                }
            )),
            400: "Bad request (missing ref photo, consent, etc.)",
            403: "Event ended or photo access disabled",
            404: "Event not found",
            429: "Too Many Requests",
        }
    )
    
    def get(self, request, event_id):
        try:
            tenant = Utility().get_tenant_from_subdomain(request)
            now = timezone.now()

            try:
                event = Events.objects.get(evnt_id=event_id)
            except Events.DoesNotExist:
                return Response({"status": "error", "message": "Event not found"}, status=404)

            # ---------- ACCESS CONTROL ----------
            # if event.photo_access_start or event.photo_access_end:
                
            # if not event.photo_access_enabled:
            #     return Response({"error": "Photo search not enabled"}, status=403)
            
            if not event.photo_access_enabled or not event.photo_access_start or not event.photo_access_end:
                if not event.photo_access_start:
                    return Response({
                        "error": "error",
                        "message": "Photo access start time has not been set.",
                        "type": "NEBL"
                    }, status=status.HTTP_400_BAD_REQUEST)  # Bad request since photo access start is required
                return Response({
                    "error": "error",
                    "message": "The event organizers have not enabled photo search yet...",
                    "type": "NEBL"
                }, status=status.HTTP_200_OK)

            # Condition 2: Check if the current time is after the photo access end time
            if event.photo_access_end and now > event.photo_access_end:
                return Response({
                    "error": "Photo access has ended",
                    "message": "This event has concluded...",
                    "type": "EEND"
                }, status=status.HTTP_403_FORBIDDEN)


            # if event.photo_access_end and now > event.photo_access_end:
            #     return Response({"error": "Photo access ended"}, status=403)
                
            user = request.user

            if not user.user_ref_photo_s3_key:
                return Response({"error": "No reference photo uploaded"}, status=400)

            if not user.user_consent_given_at:
                return Response({"error": "Consent not given"}, status=400)

            # ---------- FILTER PARAMS ----------
            tag_name = request.query_params.get("tag_name")
            closeup_only = request.query_params.get("closeup")
            categorie = request.query_params.get("categorie")
            from_date = request.query_params.get("from_date")
            to_date = request.query_params.get("to_date")

            page_number = request.query_params.get("page", 1)
            page_size = request.query_params.get("page_size", 20)

            # ---------- CACHE KEY ----------
            cache_key = (
                f"user_photo_search:"
                f"tenant={request.tenant.schema_name}:"
                f"user={user.id}:"
                f"event={event_id}:"
                f"ref={user.user_reko_face_id}:"
                f"tag={tag_name}:"
                f"closeup={closeup_only}:"
                f"cat={categorie}:"
                f"from={from_date}:"
                f"to={to_date}:"
                f"page={page_number}:"
                f"size={page_size}"
            )

            cached = cache.get(cache_key)
            if cached:
                return Response(cached)

            # ---------- REKOGNITION ----------
            collection_id = f"{tenant}_event_{event_id}"

            rek_response = rekognition.search_faces_by_image(
                CollectionId=collection_id,
                Image={'S3Object': {'Bucket': settings.AWS_S3_BUCKET_NAME, 'Name': user.user_ref_photo_s3_key}},
                FaceMatchThreshold=85.0,
            )

            matches = rek_response.get('FaceMatches', [])
            if not matches:
                empty_data = {
                    "event_id": event.evnt_id,
                    "event_name": event.evnt_name,
                    "total_matches": 0,
                    "matches": [],
                    "searched_at": now.isoformat()
                }
                cache.set(cache_key, empty_data, 300)
                return Response(empty_data)

            reko_face_ids = [m['Face']['FaceId'] for m in matches]

            # ---------- QUERYSET (LAZY, SERVER SIDE) ----------
            faces_qs = Faces.objects.select_related(
                'face_phot_id',
                'face_phot_id__phot_category'
            ).filter(
                face_reko_id__in=reko_face_ids
            )

            if tag_name:
                faces_qs = faces_qs.filter(
                    face_phot_id__photo_tag_mappings__phtg_tag__etag_name__icontains=tag_name
                )

            if categorie:
                faces_qs = faces_qs.filter(face_phot_id__phot_category__pcat_id=categorie)

            if from_date:
                faces_qs = faces_qs.filter(face_phot_id__phot_create_at__date__gte=from_date)

            if to_date:
                faces_qs = faces_qs.filter(face_phot_id__phot_create_at__date__lte=to_date)

            if closeup_only == "YES":
                from django.db.models import F, ExpressionWrapper, FloatField
                faces_qs = faces_qs.annotate(
                    face_area=ExpressionWrapper(
                        F('face_bbox_width') * F('face_bbox_height'),
                        output_field=FloatField()
                    )
                ).filter(face_area__gt=0.001)

            faces_qs = faces_qs.distinct()

            # ---------- PAGINATION ----------
            paginator = FaceSearchPagination()
            page_faces = paginator.paginate_queryset(faces_qs, request)

            faces_by_reko = {f.face_reko_id: f for f in page_faces}
            total_matches = faces_qs.count()

            # ---------- BUILD RESPONSE ----------
            results = []
            photo_keys = []

            for match in matches:
                reko_id = match['Face']['FaceId']
                similarity = match['Similarity']

                face = faces_by_reko.get(reko_id)
                if not face:
                    continue

                photo = face.face_phot_id

                results.append({
                    "phot_id": photo.phot_id,
                    "photo_s3_key": photo.phot_s3_key,
                    "photo_url": None,
                    "original_filename": photo.phot_orig_filename,
                    "similarity": round(similarity, 2),
                    "bounding_box": {
                        "left": face.face_bbox_left,
                        "top": face.face_bbox_top,
                        "width": face.face_bbox_width,
                        "height": face.face_bbox_height,
                    },
                    "photo_category": photo.phot_category.pcat_name if photo.phot_category else None,
                    "detected_at": face.face_detected_at.isoformat(),
                })

                photo_keys.append(photo.phot_s3_key)

            # ---------- PRESIGNED URL ----------
            s3_client = boto3.client('s3', region_name=settings.AWS_REGION)

            def generate_presigned_url(key):
                return s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': settings.AWS_S3_BUCKET_NAME, 'Key': key, 'ResponseContentDisposition': 'attachment', 'ResponseContentType': 'image/jpeg'},
                    ExpiresIn=3600
                )

            with ThreadPoolExecutor(max_workers=20) as executor:
                urls = list(executor.map(generate_presigned_url, photo_keys))

            for i, url in enumerate(urls):
                results[i]["photo_url"] = url

            response_data = {
                "event_id": event.evnt_id,
                "event_name": event.evnt_name,
                "total_matches": total_matches,
                "matches": results,
                "searched_at": now.isoformat()
            }

            paginated_response = paginator.get_paginated_response(response_data)

            cache.set(cache_key, paginated_response.data, 300)

            return paginated_response

        except Exception as ex:
            logger.exception("SearchUserPhotosAPIView error")
            return Response({
                "status": "error",
                "message": "Unable to get matched photos",
                "devMsg": str(ex) if settings.DEBUG else None
            }, status=500)
       
class CommonPhotosDirectUploadAPIView(APIView):
    
    @transaction.atomic
    def post(self, request, event_id):
        event = get_object_or_404(Events, evnt_id=event_id)
        
        now = timezone.now()
        
        if not event.photo_access_enabled:
                return Response({
                    "error": "error",
                    "message": "The event organizers have not enabled photo search yet...",
                    "type": "NEBL"
                }, status=status.HTTP_403_FORBIDDEN)

        if event.photo_access_end and now > event.photo_access_end:
            return Response({
                "error": "Photo access has ended",
                "message": "This event has concluded...",
                "type": "EEND"
            }, status=status.HTTP_403_FORBIDDEN)

        files = request.FILES.getlist('common_photos')  # Field name in form-data
        if not files:
            return Response({"status": "error", "message": "No photos provided"}, status=400)

        if len(files) > 100:  # Adjustable limit
            return Response({"status": "error", "message": "Maximum 100 photos per upload"}, status=400)

        s3_service = S3Service()
        tenant = request.tenant.schema_name  # Your multi-tenant logic

        uploaded_photos = []
        failed_photos = []

        for file in files:
            try:
                original_filename = file.name
                content_type = file.content_type or "image/jpeg"

                # Optional: prefix to separate curated photos in S3
                s3_key = s3_service.build_event_photo_key(
                    tenant_schema=tenant,
                    event_id=event.evnt_id,
                    original_filename=original_filename,
                    prefix="common/"   # e.g. events/123/common/highlight-abc.jpg
                )

                # Stream upload (no memory overload)
                s3_service.upload_fileobj(
                    file_obj=file,
                    key=s3_key,
                    content_type=content_type,
                    acl="private"
                )

                # Create Photos row
                photo = Photos.objects.create(
                    phot_evnt_id=event,
                    phot_s3_bucket=settings.AWS_S3_BUCKET_NAME,
                    phot_s3_key=s3_key,
                    phot_orig_filename=original_filename,
                    phot_filesize=file.size,
                    phot_status="UPLOADED",
                )

                # Auto-mark as common (default rank high = end of list)
                EventCommonPhotos.objects.create(
                    ecom_evnt_id=event,
                    ecom_phot_id=photo,
                    ecom_rank=9999,  # Organizers can later drag-reorder via manage endpoint
                    ecom_category=None,  # Optional: from request.data if you add form fields
                )

                uploaded_photos.append(str(photo.phot_id))

            except Exception as e:
                logger.error(f"Common photo upload failed for event {event.evnt_id}: {e}", exc_info=True)
                failed_photos.append(original_filename)
                continue

        # Optional: queue face indexing (non-blocking)
        if uploaded_photos:
            # If you have Celery: index_event_faces_task.delay(event.evnt_id)
            # Or call synchronously if small: index_event_faces(request)  # Adapt your existing func
            pass

        # Invalidate common photos cache
        cache.delete(f"event_common_photos_t{tenant}_e{event.evnt_id}")

        message = f"{len(uploaded_photos)} common photos uploaded successfully"
        if failed_photos:
            message += f" | {len(failed_photos)} failed: {', '.join(failed_photos[:3])}..."

        return Response({
            "status": "success",
            "message": message,
            "uploaded_photo_ids": uploaded_photos,
            "failed": failed_photos,
            "event_id": event.evnt_id
        }, status=status.HTTP_201_CREATED)

class CommonPhotosListAPIView(APIView):

    """
    GET: List all common/highlight photos for an event.
    Returns presigned S3 URLs (valid 1 hour).
    Visible to authenticated users when photo access is enabled.
    """

    authentication_classes = [EndUserJWTAuthentication]
    permission_classes = [IsEndUserAuthenticated]

    def get(self, request, event_id):
        now = timezone.now()

        # Fetch event
        event = get_object_or_404(Events, evnt_id=event_id)

        # Access window check
        if event.photo_access_start or event.photo_access_end:
            if not event.photo_access_enabled:
                return Response({
                    "status": "error",
                    "message": "Photo access is not enabled yet.",
                    "type": "NOT_ENABLED"
                }, status=status.HTTP_403_FORBIDDEN)

            if event.photo_access_end and now > event.photo_access_end:
                return Response({
                    "status": "error",
                    "message": "Photo access period has ended.",
                    "type": "ENDED"
                }, status=status.HTTP_403_FORBIDDEN)

        tenant_name = request.tenant.schema_name
        
        page = request.query_params.get("page", 1)
        page_size = request.query_params.get("page_size", 20)

        cache_key = f"common_photos_list_t{tenant_name}_e{event.evnt_id}_p{page}_ps{page_size}"
        cached = cache.get(cache_key)
        
        if cached:
            return Response(cached, status=status.HTTP_200_OK)

        # Base queryset
        common_qs = EventCommonPhotos.objects.filter(
            ecom_evnt_id=event
        ).select_related(
            'ecom_phot_id__phot_category'
        ).order_by(
            'ecom_rank', '-ecom_approved_at'
        )

        if not common_qs.exists():
            response_data = {
                "status": "success",
                "event_id": event.evnt_id,
                "event_name": event.evnt_name,
                "total": 0,
                "photos": [],
                "message": "No common photos available yet."
            }
            cache.set(cache_key, response_data, timeout=600)
            return Response(response_data, status=status.HTTP_200_OK)

        # ✅ PAGINATION (DB LEVEL)
        paginator = CommonPhotosPagination()
        page_common = paginator.paginate_queryset(common_qs, request)
        total_count = common_qs.count()

        # Prepare S3
        s3_client = boto3.client('s3', region_name=settings.AWS_REGION)

        def generate_presigned_url(key):
            try:
                return s3_client.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': settings.AWS_S3_BUCKET_NAME,
                        'Key': key,
                        'ResponseContentType': 'image/jpeg',
                        'ResponseContentDisposition': 'attachment',
                    },
                    ExpiresIn=3600
                )
            except ClientError as e:
                logger.warning(f"Presigned URL failed for {key}: {e}")
                return ""

        # Generate URLs only for page rows
        photo_keys = [item.ecom_phot_id.phot_s3_key for item in page_common]
        results = [None] * len(photo_keys)

        with ThreadPoolExecutor(max_workers=20) as executor:
            future_to_index = {
                executor.submit(generate_presigned_url, key): idx
                for idx, key in enumerate(photo_keys)
            }
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                results[idx] = future.result()

        # Build response list (page only)
        photos_list = []
        for idx, common_item in enumerate(page_common):
            photo = common_item.ecom_phot_id

            photos_list.append({
                "photo_id": str(photo.phot_id),
                "common_id": str(common_item.ecom_id),
                "s3_key": photo.phot_s3_key,
                "presigned_url": results[idx] or "",
                "original_filename": photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1],
                "rank": common_item.ecom_rank,
                "category": photo.phot_category.pcat_name if photo.phot_category else None,
                "added_at": common_item.ecom_approved_at.isoformat(),
                "filesize": photo.phot_filesize,
            })

        response_data = {
            "status": "success",
            "event_id": event.evnt_id,
            "event_name": event.evnt_name,
            "total": total_count,
            "photos": photos_list,
            "accessed_at": now.isoformat()
        }

        # Cache per page
        cache.set(cache_key, response_data, timeout=600)

        return paginator.get_paginated_response(response_data)
  
# class CommonPhotosListAPIView(APIView):
    
#     """
#     GET: List all common/highlight photos for an event.
#     Returns presigned S3 URLs (valid 1 hour).
#     Visible to authenticated users when photo access is enabled.
#     """
#     authentication_classes = [EndUserJWTAuthentication]
#     permission_classes = [IsEndUserAuthenticated]
#     # throttle_classes = [HighConcurrencyThrottle]  # reuse your throttle if needed

#     def get(self, request, event_id):
#         now = timezone.now()

#         # Fetch event
#         event = get_object_or_404(Events, evnt_id=event_id)

#         # Check photo access window (same logic as your search endpoint)
#         if event.photo_access_start or event.photo_access_end:
#             if not event.photo_access_enabled:
#                 return Response({
#                     "status": "error",
#                     "message": "Photo access is not enabled yet.",
#                     "type": "NOT_ENABLED"
#                 }, status=status.HTTP_403_FORBIDDEN)

#             if event.photo_access_end and now > event.photo_access_end:
#                 return Response({
#                     "status": "error",
#                     "message": "Photo access period has ended.",
#                     "type": "ENDED"
#                 }, status=status.HTTP_403_FORBIDDEN)

#         # Cache key (event-level, shared across users)
#         tenant_name = request.tenant.schema_name
#         cache_key = f"common_photos_list_t{tenant_name}_e{event.evnt_id}"
#         cached = cache.get(cache_key)

#         if cached:
#             return Response(cached, status=status.HTTP_200_OK)

#         # Fetch common photos with join
#         common_qs = EventCommonPhotos.objects.filter(
#             ecom_evnt_id=event
#         ).select_related('ecom_phot_id__phot_category').order_by('ecom_rank', '-ecom_approved_at')

#         if not common_qs.exists():
#             response_data = {
#                 "status": "success",
#                 "event_id": event.evnt_id,
#                 "event_name": event.evnt_name,
#                 "total": 0,
#                 "photos": [],
#                 "message": "No common photos available yet."
#             }
#             cache.set(cache_key, response_data, timeout=600)  # 10 minutes
#             return Response(response_data, status=status.HTTP_200_OK)

#         # Prepare data
#         s3_client = boto3.client('s3', region_name=settings.AWS_REGION)

#         def generate_presigned_url(key):
#             try:
#                 return s3_client.generate_presigned_url(
#                     'get_object',
#                     Params={
#                         'Bucket': settings.AWS_S3_BUCKET_NAME,
#                         'Key': key,
#                         'ResponseContentType': 'image/jpeg',
#                         'ResponseContentDisposition': 'attachment',  # for direct display
#                     },
#                     ExpiresIn=3600  # 1 hour
#                 )
#             except ClientError as e:
#                 logger.warning(f"Presigned URL failed for {key}: {e}")
#                 return None

#         photo_keys = [item.ecom_phot_id.phot_s3_key for item in common_qs]
#         results = [None] * len(photo_keys)

#         with ThreadPoolExecutor(max_workers=20) as executor:
#             future_to_index = {
#                 executor.submit(generate_presigned_url, key): idx
#                 for idx, key in enumerate(photo_keys)
#             }

#             for future in as_completed(future_to_index):
#                 idx = future_to_index[future]
#                 url = future.result()
#                 results[idx] = url

#         # Build final response list
#         photos_list = []
#         for idx, common_item in enumerate(common_qs):
#             photo = common_item.ecom_phot_id
#             url = results[idx]

#             photos_list.append({
#                 "photo_id": str(photo.phot_id),
#                 "common_id": str(common_item.ecom_id),  # useful for admin updates/deletes
#                 "s3_key": photo.phot_s3_key,
#                 "presigned_url": url or "",
#                 "original_filename": photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1],
#                 "rank": common_item.ecom_rank,
#                 "category": photo.phot_category.pcat_name if photo.phot_category else None,
#                 "added_at": common_item.ecom_approved_at.isoformat(),
#                 "filesize": photo.phot_filesize,
#             })

#         response_data = {
#             "status": "success",
#             "event_id": event.evnt_id,
#             "event_name": event.evnt_name,
#             "total": len(photos_list),
#             "photos": photos_list,
#             "accessed_at": now.isoformat()
#         }

#         # Cache for 10 minutes (common photos change less frequently)
#         cache.set(cache_key, response_data, timeout=600)

#         return Response(response_data, status=status.HTTP_200_OK)
    
class BulkPhotoSignedURLView(APIView):

    def post(self, request):
        try:
            data = request.data

            photo_ids = data.get("photo_ids", [])

            if not photo_ids:
                return Response(
                    {"error": "No photos selected"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            photos = Photos.objects.filter(phot_id__in=photo_ids)

            if not photos.exists():
                return Response(
                    {"error": "No photos found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            s3 = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

            signed_files = []

            for photo in photos:
                try:
                    signed_url = s3.generate_presigned_url(
                        'get_object',
                        Params={
                            'Bucket': photo.phot_s3_bucket,
                            'Key': photo.phot_s3_key
                        },
                        ExpiresIn=300
                    )

                    signed_files.append({
                        "photo_id": str(photo.phot_id),
                        "filename": photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1],
                        "url": signed_url
                    })

                except Exception as e:
                    logger.error(
                        f"Signed URL generation failed for photo {photo.phot_id}: {e}",
                        exc_info=True
                    )
                    continue

            if not signed_files:
                logger.error("Signed URL generation failed for all selected photos", exc_info=True)
                return Response(
                    {"error": "Failed to generate download links"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            return Response(
                {"files": signed_files},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(
                f"Bulk signed URL API failed: {e}",
                exc_info=True
            )
            return Response(
                {"error": "Something went wrong"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserBulkPhotoSignedURLView(APIView):

    authentication_classes = [EndUserJWTAuthentication]
    permission_classes = [IsEndUserAuthenticated]

    def post(self, request):
        try:
            data = request.data

            photo_ids = data.get("photo_ids", [])

            if not photo_ids:
                return Response(
                    {"error": "No photos selected"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            photos = Photos.objects.filter(phot_id__in=photo_ids)

            if not photos.exists():
                return Response(
                    {"error": "No photos found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            s3 = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

            signed_files = []

            for photo in photos:
                try:
                    signed_url = s3.generate_presigned_url(
                        'get_object',
                        Params={
                            'Bucket': photo.phot_s3_bucket,
                            'Key': photo.phot_s3_key
                        },
                        ExpiresIn=300
                    )

                    signed_files.append({
                        "photo_id": str(photo.phot_id),
                        "filename": photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1],
                        "url": signed_url
                    })

                except Exception as e:
                    logger.error(
                        f"Signed URL generation failed for photo {photo.phot_id}: {e}",
                        exc_info=True
                    )
                    continue

            if not signed_files:
                logger.error("Signed URL generation failed for all selected photos", exc_info=True)
                return Response(
                    {"error": "Failed to generate download links"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            return Response(
                {"files": signed_files},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(
                f"Bulk signed URL API failed: {e}",
                exc_info=True
            )
            return Response(
                {"error": "Something went wrong"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )




class QRApiGenerate(APIView):
    
    def __init__(self):
        self.service = QRPosterGeneratorService()
        self.log = logging.getLogger(__name__)


    def post(self, request, subRoute=None):
        try:            
            if subRoute == 'generate_qr_poster':
                return self.service.generate_qr_poster(request)  # ← ADD THIS
            
            else:
                return Response(
                    {'error': 'Invalid subroute'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except Exception as e:
            self.log.error(f"Exception in EventsAPIViewController: {e}")
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        


class BulkStreamDownloadView(APIView):
    """
    Stream multiple files one by one without leaving page
    Endpoint: POST /bulk-stream-download/
    
    Returns streaming response - browser downloads each file sequentially
    """
    
    authentication_classes = [EndUserJWTAuthentication]
    permission_classes = [IsEndUserAuthenticated]

    def post(self, request):
        try:
            data = request.data
            photo_ids = data.get("photo_ids", [])

            if not photo_ids:
                return Response(
                    {"error": "No photos selected"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get all photos from DB
            photos = Photos.objects.filter(phot_id__in=photo_ids)

            if not photos.exists():
                return Response(
                    {"error": "No photos found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Create S3 client
            s3 = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

            # Generator function to stream files
            def stream_files():
                for photo in photos:
                    try:
                        # Get file from S3
                        s3_obj = s3.get_object(
                            Bucket=photo.phot_s3_bucket,
                            Key=photo.phot_s3_key
                        )
                        
                        # Stream the file in chunks
                        for chunk in s3_obj['Body'].iter_chunks(chunk_size=8192):
                            yield chunk
                            
                    except Exception as e:
                        logger.error(f"Failed to stream photo {photo.phot_id}: {e}")
                        continue

            # Return streaming response
            response = StreamingHttpResponse(
                stream_files(),
                content_type='application/octet-stream'
            )
            
            # Set filename for download (uses first photo name)
            first_photo = photos.first()
            filename = first_photo.phot_orig_filename or f"photos_{len(photos)}.zip"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            return response

        except Exception as e:
            logger.error(f"Bulk stream download failed: {e}", exc_info=True)
            return Response(
                {"error": "Download failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

from django.http import StreamingHttpResponse

class SingleStreamDownloadView(View):
    """
    Stream a single file - supports both header and query param auth
    Endpoint: GET /stream-download/<photo_id>/
    """

    def get(self, request, photo_id):
        try:
            # Get token from Authorization header OR query param
            token = None
            
            # Try Authorization header first (for fetch requests)
            auth_header = request.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]  # Remove "Bearer " prefix
            
            # Fallback to query param (for iOS tab opening)
            if not token:
                token = request.GET.get('token')
            
            if not token:
                logger.warning("No token provided for stream download")
                return Response(
                    {"error": "Unauthorized"},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Validate token using JWT authentication
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(token)
                # Token is valid, user is authenticated
                user = jwt_auth.get_user(validated_token)
            except InvalidToken as e:
                logger.warning(f"Invalid token: {e}")
                return Response(
                    {"error": "Invalid token"},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Get photo from DB
            from apps.events.models import Photos
            
            photo = Photos.objects.get(phot_id=photo_id)
            
            # Create S3 client
            s3 = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

            # Get object from S3
            s3_obj = s3.get_object(
                Bucket=photo.phot_s3_bucket,
                Key=photo.phot_s3_key
            )

            # Get filename
            filename = photo.phot_orig_filename or photo.phot_s3_key.split('/')[-1]

            # Stream response
            response = StreamingHttpResponse(
                s3_obj['Body'].iter_chunks(chunk_size=8192),
                content_type='application/octet-stream'
            )

            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            response['Content-Length'] = str(s3_obj.get('ContentLength', 0))

            return response

        except Exception as e:
            logger.error(f"Stream download failed: {e}", exc_info=True)
            return Response(
                {"error": "Download failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

