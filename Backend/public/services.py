# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from apps.utility.firebase_service import FirebaseService

logger = logging.getLogger(__name__)

class centralLoginServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)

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

    def _build_local_redirect_url(self, request, path, host=None):
        protocol = "https://" if request.is_secure() else "http://"
        return f"{protocol}{host or request.get_host()}{path}"

    def _build_tenant_local_host(self, tenant):
        base_domain = getattr(settings, 'BASE_DOMAIN', '')
        if not base_domain:
            return ''
        return f"{tenant.schema_name}.{base_domain}"
    
    # def login(self, request):
        
    #     """
    #     Handle POST request for login.

    #     Authenticates the user, creates a session, and determines redirect URL.
    #     For tenant users, redirects to their subdomain dashboard using tenant.domains.

    #     Returns JSON response with status, message, user details, and redirect_url.
        
    #     """
        
        
    #     username = request.data.get('username') or request.data.get('email')
    #     password = request.data.get('password')

    #     if not username or not password:
    #         return Response({
    #             "status": "error",
    #             "message": "Username/email and password are required."
    #         }, status=status.HTTP_400_BAD_REQUEST)

    #     decrypted_password = self.utility.decryptRSAString(password)

    #     user = authenticate(request, username=username, password=decrypted_password)
    #     if not user:
    #         logger.warning(f"Failed login attempt for {username}")
            
    #         return Response({
    #             "status": "error",
    #             "message": "Invalid credentials."
    #         }, status=status.HTTP_200_OK)

    #     if not user.is_active:
    #         return Response({
    #             "status": "error",
    #             "message": "Account is disabled."
    #         }, status=status.HTTP_200_OK)

    #     # Perform login to create session cookie (shared across subdomains)
    #     login(request, user)
    #     logger.info(f"User {user.email} logged in successfully via API")

    #     # Dynamically build base URL
    #     protocol = "https://" if request.is_secure() else "http://"
    #     base_domain = settings.BASE_DOMAIN  # e.g., "myapp.test" or "localhost"

    #     # Decide redirect URL
    #     if user.is_superuser:
    #         redirect_url = f"{protocol}{base_domain}/mainadmin/dashboard/"
            
    #     else:
    #         # Get all tenants user belongs to (includes public)
    #         user_tenants = user.tenants.all()

    #         if not user_tenants.exists():
    #             return Response({
    #                 "status": "error",
    #                 "message": _("No tenant assigned to this user.")
    #             }, status=status.HTTP_403_FORBIDDEN)

    #         # Exclude the public tenant
    #         client_tenants = user_tenants.exclude(schema_name=settings.PUBLIC_SCHEMA_NAME)  # 'public'

    #         if not client_tenants.exists():
    #             return Response({
    #                 "status": "error",
    #                 "message": _("No client tenant assigned to this user.")
    #             }, status=status.HTTP_403_FORBIDDEN)

    #         # Pick the first client tenant
    #         tenant = client_tenants.first()
    #         tenant_domain = tenant.domains.first().domain  # e.g., "demo1.myapp.test" or "demo1.localhost"

    #         redirect_url = f"{protocol}{tenant_domain}/clientadmin/dashboard/"
    #     return Response({
    #         "status": "success",
    #         "message": "Login successful",
    #         "user": {
    #             "id": user.id,
    #             "email": user.email,
    #             "is_staff": user.is_staff,
    #             "is_superuser": user.is_superuser,
    #         },
    #         "redirect_url": redirect_url
    #     }, status=status.HTTP_200_OK)
    
    
    def get_profile_details(self, request):
        user = request.user
        logger.info(f"DEBUG get_profile_details: COOKIES={request.COOKIES}")
        logger.info(f"DEBUG get_profile_details: session_key={request.session.session_key}")
        logger.info(f"DEBUG get_profile_details: user={user}, is_authenticated={user.is_authenticated}")
        if not user.is_authenticated:
            return Response({"id": None, "email": None}, status=401)
        return Response({
            "id": user.id,
            "email": user.email,
            "last_login": user.last_login,
        })
    
    def login(self, request):
        
        """
        Handle POST request for login.

        Authenticates the user, creates a session, and determines redirect URL.
        For tenant users, redirects to their subdomain dashboard using tenant.domains.

        Returns JSON response with status, message, user details, and redirect_url.
        
        """
        
        username = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')

        if not username or not password:
            return Response({
                "status": "error",
                "message": "Username/email and password are required."
            }, status=status.HTTP_400_BAD_REQUEST)

        decrypted_password = self.utility.decryptRSAString(password)

        # Check if user exists first (for precise error messages)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        user_exists = False
        try:
            # Check by email or username
            if '@' in username:
                user_exists = User.objects.filter(email=username).exists()
            else:
                user_exists = User.objects.filter(username=username).exists()
        except Exception as e:
            logger.error(f"Error checking user existence: {str(e)}")
        
        # If user doesn't exist, return specific error
        if not user_exists:
            logger.warning(f"Failed login attempt - user not found: {username}")
            return Response({
                "status": "error",
                "message": "Invalid email address or email not found",
                "error_type": "invalid_email"
            }, status=status.HTTP_200_OK)

        # Authenticate user
        user = authenticate(request, username=username, password=decrypted_password)
        
        if not user:
            # User exists but password is wrong
            logger.warning(f"Failed login attempt - incorrect password for: {username}")
            return Response({
                "status": "error",
                "message": "Incorrect password",
                "error_type": "invalid_password"
            }, status=status.HTTP_200_OK)

        if not user.is_active:
            return Response({
                "status": "error",
                "message": "Account is disabled."
            }, status=status.HTTP_200_OK)

        # Perform login to create session cookie (shared across subdomains)
        from django.contrib.auth import login as auth_login
        
        auth_login(request, user)
        logger.info(f"User {user.email} logged in successfully via API")

        # Dynamically build base URL
        protocol = "https://" if request.is_secure() else "http://"
        request_host = request.get_host()
        base_domain = settings.BASE_DOMAIN  # e.g., "myapp.test" or "localhost"
        use_request_host = self._is_local_host(request_host)

        # Decide redirect URL
        if user.is_superuser:
            if use_request_host:
                redirect_url = self._build_local_redirect_url(request, '/mainadmin/dashboard/')
            else:
                redirect_url = f"{protocol}{base_domain}/mainadmin/dashboard/"
            
        else:
            # Get all tenants user belongs to (includes public)
            user_tenants = user.tenants.all()

            if not user_tenants.exists():
                return Response({
                    "status": "error",
                    "message": _("No tenant assigned to this user.")
                }, status=status.HTTP_403_FORBIDDEN)

            # Exclude the public tenant
            client_tenants = user_tenants.exclude(schema_name=settings.PUBLIC_SCHEMA_NAME)  # 'public'

            if not client_tenants.exists():
                return Response({
                    "status": "error",
                    "message": _("No client tenant assigned to this user.")
                }, status=status.HTTP_403_FORBIDDEN)

            # Pick the first client tenant
            tenant = client_tenants.first()
            # ALWAYS build the tenant subdomain URL so the browser lands on the correct schema.
            # e.g.  nimaisoft.127.0.0.1.nip.io:8001  rather than  127.0.0.1.nip.io:8001
            if use_request_host:
                redirect_host = self._build_tenant_local_host(tenant) or request_host
                redirect_url = self._build_local_redirect_url(
                    request,
                    '/clientadmin/dashboard/',
                    host=redirect_host,
                )
            else:
                tenant_domain_obj = tenant.domains.filter(
                    domain__icontains=settings.BASE_DOMAIN
                ).first() or tenant.domains.first()
                tenant_domain = tenant_domain_obj.domain

                # redirect_url = f"{protocol}{tenant_domain}:8000/clientadmin/dashboard/"
                redirect_url = f"{protocol}{tenant_domain}/clientadmin/dashboard/"
            
        return Response({
            "status": "success",
            "message": "Login successful",
            "user": {
                "id": user.id,
                "email": user.email,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
                "last_login":user.last_login
            },
            "redirect_url": redirect_url
        }, status=status.HTTP_200_OK)
    
    
    def send_login_web_notificaton(self, request):
        """
        API endpoint to trigger a "Login Successful" web push notification.
        
        - Called from frontend AFTER successful login + FCM token registration.
        - Uses authenticated user (request.user).
        - Builds absolute action_url based on current tenant subdomain.
        - Graceful if no tokens exist.
        """
        user = request.user

        
        if not user.is_authenticated:
            return Response(
                {"status": "error", "message": "Authentication required"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            # Get Firebase service (adjust instantiation to match your project)
            firebase_service = FirebaseService()  # or self.firebase_service, import, etc.

            # Build absolute redirect URL based on current tenant domain
            # protocol = "https://" if request.is_secure() else "http://"
            protocol = "https://" 
            
            # In django-tenants: request.tenant is available via middleware
            if hasattr(request, 'tenant') and request.tenant:
                tenant_domain = request.tenant.domain_url  # most common attribute
                # Alternative patterns (use what matches your models):
                # tenant_domain = request.tenant.get_primary_domain().domain
                # tenant_domain = request.tenant.domains.first().domain
            else:
                # Fallback for public schema or misconfig
                tenant_domain = request.get_host()  
            if user.is_superuser:
                redirect_path = '/mainadmin/dashboard/'
                full_url = f"{protocol}{settings.BASE_DOMAIN}{redirect_path}"  # e.g. skelite.in
            else:
                redirect_path = '/clientadmin/dashboard/'
                full_url = f"{protocol}{tenant_domain}{redirect_path}" 

            title = "Welcome Back! 🎉"
            body = f"You've successfully logged in to Evomoments Frame as {user.email.split('@')[0]}."

            data = {
                'action': 'dashboard',
                'test': 'false',
                'action_url': full_url,  # ← absolute URL — most reliable for web push
                # Optional stylish fields (your SW supports them)
                # 'icon': '/static/images/logos/app-logo-192.png',
                # 'image': 'https://skelite.in/static/images/login-success-hero.jpg',
            }

            result = firebase_service.send_notification(
                user=user,
                title=title,
                body=body,
                notification_type='login_success',
                data=data,
            )

            logger.info(
                f"Login success notification triggered for {user.email} | "
                f"Success: {result['success']}, Failed: {result['failed']}, "
                f"Tokens processed: {result.get('tokens_sent', 0)} | "
                f"Redirect URL used: {full_url}"
            )

            return Response({
                "status": "success",
                "message": "Login notification triggered",
                "details": {
                    "sent": result['success'],
                    "failed": result['failed'],
                    "tokens_processed": result.get('tokens_sent', 0),
                    "redirect_url": full_url
                }
            }, status=status.HTTP_200_OK)

        except AttributeError as ae:
            # Catch if request.tenant or domain_url missing
            logger.warning(f"Tenant domain resolution failed: {str(ae)}")
            return Response({
                "status": "error",
                "message": "Could not determine tenant domain (check middleware)"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            logger.warning(
                f"Failed to trigger login notification for {user.email}: {str(e)}",
                exc_info=True
            )
            return Response({
                "status": "error",
                "message": "Failed to send notification (logged for review)"
            }, status=status.HTTP_200_OK)  # 200 so frontend continues
    
    def logout(self, request):
        try:
            logout(request)
            return Response({
                    'status': 'success',
                    'message': 'logout successfully',
                }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error('Error in logout POST method: %s', str(e), exc_info=True)
            return Response({'status': ResStatus.error.value, 'message': 'Internal server error.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def changePassword(self, request):
        try:
        
            user = request.user

            if not user or not user.is_authenticated:
                return Response({
                    "status": "error",
                    "message": "Authentication required."
                }, status=status.HTTP_401_UNAUTHORIZED)

            old_password = request.data.get('oldPwd')
            new_password = request.data.get('newPwd')
            confirm_password = request.data.get('confirmPwd')

            if not old_password or not new_password or not confirm_password:
                return Response({
                    "status": "error",
                    "message": "All password fields are required."
                }, status=status.HTTP_200_OK)

            # 🔐 Decrypt RSA encrypted passwords
            decrypted_old = self.utility.decryptRSAString(old_password)
            decrypted_new = self.utility.decryptRSAString(new_password)
            decrypted_confirm = self.utility.decryptRSAString(confirm_password)

            # ✅ Check old password is correct
            if not user.check_password(decrypted_old):
                return Response({
                    "status": "error",
                    "message": "Old password is incorrect."
                }, status=status.HTTP_200_OK)

            # ✅ Check new and confirm match
            if decrypted_new != decrypted_confirm:
                return Response({
                    "status": "error",
                    "message": "New password and confirm password do not match."
                }, status=status.HTTP_200_OK)

            # ✅ Prevent same password reuse
            if user.check_password(decrypted_new):
                return Response({
                    "status": "error",
                    "message": "New password cannot be same as old password."
                }, status=status.HTTP_200_OK)

            # ✅ Validate password strength (Django validators)
            try:
                validate_password(decrypted_new, user)
            except ValidationError as e:
                return Response({
                    "status": "error",
                    "message": list(e.messages)[0]
                }, status=status.HTTP_200_OK)

            # ✅ Set new password
            user.set_password(decrypted_new)
            user.save()

            # ✅ Keep user logged in after password change
            update_session_auth_hash(request, user)

            logger.info(f"User {user.email} changed password successfully")

            return Response({
                "status": "success",
                "message": "Password changed successfully."
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error('Error in change password POST method: %s', str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    def register(self, request):
        """
        Create a new admin user account.
        Expects: email, first_name, last_name, password (RSA-encrypted)
        """
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()

            email = request.data.get('email', '').strip()
            first_name = request.data.get('first_name', '').strip()
            last_name = request.data.get('last_name', '').strip()
            encrypted_password = request.data.get('password', '')

            if not email or not encrypted_password:
                return Response({
                    'status': 'error',
                    'message': 'Email and password are required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if User.objects.filter(email=email).exists():
                return Response({
                    'status': 'error',
                    'message': 'An account with this email already exists.'
                }, status=status.HTTP_200_OK)

            decrypted_password = self.utility.decryptRSAString(encrypted_password)

            user = User.objects.create_user(
                username=email,
                email=email,
                password=decrypted_password,
                first_name=first_name,
                last_name=last_name,
            )
            user.save()

            logger.info(f'New admin user registered: {email}')

            return Response({
                'status': 'success',
                'message': 'Account created successfully.',
                'user': {
                    'id': user.id,
                    'email': user.email,
                }
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f'Error in register: {str(e)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Registration failed. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def client_admin_users_tabledata(self, request):

        return Response({
            "status": "success",
            "data": []  # replace with real data
        })
        
