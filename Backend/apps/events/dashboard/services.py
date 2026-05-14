# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from .models import *
from .serializers import *
from django.contrib.auth import get_user_model
from apps.tenants.models import *
from django_tenants.utils import get_tenant_model
from apps.tenantsidemenu.models import *
from tenant_users.tenants.utils import get_current_tenant
from django.db import transaction
from django_tenants.utils import schema_context
from django.utils import timezone
from apps.events.models import *
from tenant_users.permissions.models import UserTenantPermissions

logger = logging.getLogger(__name__)

class dashboardServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
               
    def get_dashboard_counts(self, request, from_date=None, to_date=None):
        try:
            events_qs = Events.objects.all()
            event_photos_qs = Photos.objects.all()
            admin_users_qs = UserTenantPermissions.objects.all()

            # Apply date filters
            if from_date:
                events_qs = events_qs.filter(evnt_created__date__gte=from_date)
                event_photos_qs = event_photos_qs.filter(phot_uploaded_at__date__gte=from_date)
                admin_users_qs = admin_users_qs.filter(created_at__date__gte=from_date)

            if to_date:
                events_qs = events_qs.filter(evnt_created__date__lte=to_date)
                event_photos_qs = event_photos_qs.filter(phot_uploaded_at__date__lte=to_date)
                admin_users_qs = admin_users_qs.filter(created_at__date__lte=to_date)

            response_data = {
                'events_count': events_qs.count(),
                'event_photos_count': event_photos_qs.count(),
                'admin_users_count': admin_users_qs.count(),
                'notifications_count':0
            }

            return Response({
                'status': 'success',
                'message': 'Dashboard counts retrieved successfully.',
                'data': response_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                'Error in get tenant dashboard counts: %s',
                str(e),
                exc_info=True
            )
            return Response({
                'status': 'error',
                'message': 'Unable to get dashboard counts. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    
        """
        PATCH API to change a user's password.
        Payload: {"id": 1, "password": "newStrongPassword123!"}
        """
        try:
            
            user_id = request.data.get('id')
            new_password = request.data.get('password')
            
            password = self.utility.decryptRSAString(new_password)
            if not user_id:
                return Response({
                    'status': 'error',
                    'message': 'User ID is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if not password:
                return Response({
                    'status': 'error',
                    'message': 'New password is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Optional: Enforce minimum password strength
            if len(password) < 8:
                return Response({
                    'status': 'error',
                    'message': 'Password must be at least 8 characters long.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get current tenant context (for logging/security)
            current_tenant = get_current_tenant()
            if not current_tenant:
                return Response({
                    'status': 'error',
                    'message': 'No tenant context found.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if current_tenant.schema_name == 'public':
                return Response({
                    'status': 'error',
                    'message': 'Cannot change password directly in public schema.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # === ATOMIC OPERATION: Update password safely in public schema ===
            with transaction.atomic():
                with schema_context('public'):
                    try:
                        user = User.objects.get(id=user_id)
                    except User.DoesNotExist:
                        return Response({
                            'status': 'error',
                            'message': 'User not found.'
                        }, status=status.HTTP_404_NOT_FOUND)

                    # Prevent changing password of already soft-deleted users
                    if getattr(user, 'is_deleted', False):
                        return Response({
                            'status': 'error',
                            'message': 'Cannot change password of deleted user.'
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # Set the new password (Django hashes it automatically)
                    user.set_password(password)
                    user.save()

                    # logger.info(
                    #     "Password changed successfully for user ID %s (email: %s) by %s in tenant %s",
                    #     user.id, user.email, request.user.email, current_tenant.schema_name
                    # )

            return Response({
                'status': 'success',
                'message': 'Password changed successfully.'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error('Error in change_password: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to change password. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)