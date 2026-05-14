# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from .models import *
from .serializers import *
from tenant_users.permissions.models import UserTenantPermissions
from django_tenants.utils import get_tenant_model, schema_context
from apps.events.models import *
from apps.console.models import *
from django_tenants.utils import schema_context
from tenant_users.tenants.utils import get_current_tenant
from django.db import transaction
from apps.tenants.models import *
from django_tenants.utils import schema_context, get_public_schema_name
from django.db.models import Count, Sum, Q
from django.contrib.auth import update_session_auth_hash
logger = logging.getLogger(__name__)

class UserServices:
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
        
    def get_dashboard_counts(self, request, from_date=None, to_date=None):
        try:
            from django.db.models import Count, Sum, Q, Avg
            from django_tenants.utils import schema_context, get_tenant_model
            
            Tenant = get_tenant_model()
            
            # Get date filters from request
            from_date = request.GET.get('from_date')
            to_date = request.GET.get('to_date')
            
            # Helper function to apply date filters
            def apply_date_filter(queryset, date_field='created_at'):
                if from_date:
                    queryset = queryset.filter(**{f'{date_field}__date__gte': from_date})
                if to_date:
                    queryset = queryset.filter(**{f'{date_field}__date__lte': to_date})
                return queryset
            
            # 1. TENANTS
            tenants_qs = apply_date_filter(Tenant.objects.all())
            tenants_count = tenants_qs.count()
            
            # 2. DOMAINS
            domains_qs = apply_date_filter(Domain.objects.all())
            domains_count = domains_qs.count()
            
            # 3. PACKAGES
            packages_active = Package.objects.filter(pckg_status='AC').count()
            packages_total = Package.objects.count()
            
            # 4. SUBSCRIPTIONS
            subscriptions_qs = apply_date_filter(TenantSubscription.objects.all())
            
            subscriptions_stats = {
                'total': subscriptions_qs.count(),
                'active': subscriptions_qs.filter(status='ACTIVE').count(),
                'expired': subscriptions_qs.filter(status='EXPIRED').count(),
                'cancelled': subscriptions_qs.filter(status='CANCELLED').count(),
                'scheduled': subscriptions_qs.filter(status='SCHEDULED').count(),
            }
            
            # Subscriptions by package
            subscriptions_by_package = subscriptions_qs.values(
                'package__pckg_name'
            ).annotate(count=Count('id')).order_by('-count')
            
            # 5. SIGNUP LEADS
            signups_qs = apply_date_filter(TenantSignup.objects.all())
            
            signups_stats = {
                'total': signups_qs.count(),
                'initiated': signups_qs.filter(status='INITIATED').count(),
                'payment_pending': signups_qs.filter(status='PAYMENT_PENDING').count(),
                'active': signups_qs.filter(status='ACTIVE').count(),
                'failed': signups_qs.filter(status='FAILED').count(),
                'expired': signups_qs.filter(status='EXPIRED').count(),
            }
            
            # Conversion rate
            conversion_rate = 0
            if signups_stats['total'] > 0:
                conversion_rate = round(
                    (signups_stats['active'] / signups_stats['total']) * 100, 2
                )
            
            # 6. PAYMENTS
            payments_qs = apply_date_filter(TenantSignupPayment.objects.all())
            payments_stats = {
                'total': payments_qs.count(),
                'successful': payments_qs.filter(status='SUCCESS').count(),
                'failed': payments_qs.filter(status='FAILED').count(),
                'pending': payments_qs.filter(status='CREATED').count(),
                'refunded': payments_qs.filter(status='REFUNDED').count(),
            }
            
            # Revenue calculation
            total_revenue = payments_qs.filter(status='SUCCESS').aggregate(
                total=Sum('amount')
            )['total'] or 0
            
            # Revenue by gateway
            revenue_by_gateway = payments_qs.filter(status='SUCCESS').values(
                'gateway'
            ).annotate(
                total=Sum('amount'),
                count=Count('id')
            ).order_by('-total')
            
            # 7. USERS
            gbl_users_qs = apply_date_filter(User.objects.all())
            
            global_users_count = gbl_users_qs.count()
            
            # Admin users count (across all tenant schemas)
            admin_users_count = 0
            for tenant in tenants_qs:
                
                with schema_context(tenant.schema_name):
                    qs = UserTenantPermissions.objects.all()
                    
                    if from_date:
                        qs = qs.filter(created_at__date__gte=from_date)
                    if to_date:
                        qs = qs.filter(created_at__date__lte=to_date)
                        
                    admin_users_count += qs.count()
            
            # Average admin users per tenant
            avg_admin_per_tenant = 0
            if tenants_count > 0:
                avg_admin_per_tenant = round(admin_users_count / tenants_count, 2)
            
            # 8. PAYMENT GATEWAYS
            active_gateways = PaymentGatewayConfig.objects.filter(
                pgty_status='AC'
            ).count()
            
            # 9. BANK ACCOUNTS
            active_bank_accounts = BankAccount.objects.filter(
                baac_status='AC'
            ).count()
            
            # Build response
            response_data = {
                # Tenants
                'tenants_count': tenants_count,
                'domains_count': domains_count,
                
                # Packages
                'packages': {
                    'total': packages_total,
                    'active': packages_active,
                },
                
                # Subscriptions
                'subscriptions': subscriptions_stats,
                'subscriptions_by_package': list(subscriptions_by_package),
                
                # Leads/Signups
                'signups': signups_stats,
                'conversion_rate': conversion_rate,
                
                # Payments & Revenue
                'payments': payments_stats,
                'revenue': {
                    'total': float(total_revenue),
                    'by_gateway': list(revenue_by_gateway),
                },
                
                # Users
                'users': {
                    'global': global_users_count,
                    'admin_total': admin_users_count,
                    'avg_admin_per_tenant': avg_admin_per_tenant,
                },
                
                # System
                'system': {
                    'active_payment_gateways': active_gateways,
                    'active_bank_accounts': active_bank_accounts,
                },
                
                # Legacy fields (for backward compatibility)
                'tenants_count': tenants_count,
                'domains_count': domains_count,
                'admin_users_count': admin_users_count,
                'global_users': global_users_count,
                'notifications_count': 0,
            }
            
            return Response({
                'status': 'success',
                'message': 'Main admin dashboard counts retrieved successfully.',
                'data': response_data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(
                'Error in main admin dashboard counts: %s',
                str(e),
                exc_info=True
            )
            return Response({
                'status': 'error',
                'message': 'Unable to get main admin dashboard counts.',
                'details': str(e) if settings.DEBUG else None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)  
            
    def platform_admin_users_table_data(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'profile__created_at')
            ordering_dir = request.data.get('order[0][dir]', 'desc')

            search_email = request.data.get('columns[0][search][value]')
            # search_fromdate = request.data.get('columns[1][search][value]')
            # search_todate = request.data.get('columns[2][search][value]')

            # 🔥 Correct for your structure
            queryset = UserTenantPermissions.objects.filter(
                is_superuser=True,
                profile__is_active=True,
                profile__is_deleted=False
            ).select_related('profile')

            # Filtering
            if search_email:
                queryset = queryset.filter(profile__email__icontains=search_email)

            total_count = queryset.count()

            if ordering_dir == 'desc':
                ordering_col = f'-{ordering_col}'

            queryset = queryset.order_by(ordering_col)

            filtered_count = queryset.count()

            queryset = queryset[start:start + length]

            total_opts = SideMenuItem.objects.filter(
                smnu_item_status='AC'
            ).count()

            result_data = []

            for perm in queryset:
                user = perm.profile

                enabled_opts = UserSideMenuPermission.objects.filter(
                    usmp_user=user
                ).count()

                options = list(
                    UserSideMenuPermission.objects.filter(
                        usmp_user=user
                    ).values_list('usmp_item', flat=True)
                )

                result_data.append({
                    "id": user.id,
                    "email": user.email,
                    "is_active": user.is_active,
                    "is_superuser": perm.is_superuser,
                    "created_at": user.created_at,
                    "last_login": user.last_login,
                    "enabled_opts": enabled_opts,
                    "options": options,
                    "total_opts": total_opts
                })

            return Response({
                "draw": draw,
                "recordsTotal": total_count,
                "recordsFiltered": filtered_count,
                "data": result_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Error fetching platform admin users: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                   
    def admin_users_table_data(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'id')
            ordering_dir = request.data.get('order[0][dir]', 'asc')
            
            serch_username = request.data.get('columns[0][search][value]')
            serch_fromdate= request.data.get('columns[1][search][value]')
            serch_todate = request.data.get('columns[2][search][value]')
            
            queryset = UserTenantPermissions.objects.filter(
                is_superuser=True,
                profile__is_active=True,
                profile__is_deleted=False
            ).select_related('profile')
            
            if serch_username:
                queryset = queryset.filter(profile__email__icontains = serch_username)
                
            if serch_fromdate:
                queryset = queryset.filter(created_at__gte = serch_fromdate)
                
            if serch_todate:
                queryset = queryset.filter(created_at__lte = serch_todate)

            # Total records (before filtering)
            total_count = UserTenantPermissions.objects.count()

            # Apply ordering
            if ordering_col:
                if ordering_dir == 'desc':
                    ordering_col = f'-{ordering_col}'
                queryset = queryset.order_by(ordering_col)

            # For search (if you add it later)
            filtered_count = queryset.count()

            # Pagination
            queryset = queryset[start:start + length]

            serializer = mainAdminUserTenantPermissionsSerializer(queryset, many=True)
            
            result_dict = []
            
            for user_data in serializer.data:
                user_id = user_data['user']['id']
                user_instance = User.objects.get(id=user_id)
                
                enabled_opts = UserSideMenuPermission.objects.filter(usmp_user=user_instance).count()
                options = UserSideMenuPermission.objects.filter(usmp_user=user_instance).values_list('usmp_item', flat=True)
                total_opts = SideMenuItem.objects.filter(smnu_item_status='AC').count()
               
                user_data.update({
                    'enabled_opts': enabled_opts,
                    'options': list(options),
                    'total_opts': total_opts
                })

                result_dict.append(user_data)
            
            return Response({
                'draw': draw,
                'recordsTotal': total_count,
                'recordsFiltered': filtered_count,
                'data': result_dict
            })

        except Exception as e:
            logger.error('Error in tenant users table data: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Internal server error.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def add_admin_user(self, request):
        try:
            email = request.data.get('username')
            encrypted_password = request.data.get('password')

            if not email or not encrypted_password:
                return Response({
                    'status': 'error',
                    'message': 'Email and password are required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            password = self.utility.decryptRSAString(encrypted_password)

            current_tenant = get_current_tenant()

            if not current_tenant:
                return Response({
                    'status': 'error',
                    'message': 'No tenant context found.'
                }, status=status.HTTP_400_BAD_REQUEST)

            public_schema = get_public_schema_name()

            with transaction.atomic():

                # 🔥 STEP 1 — CHECK USER EXISTS IN PUBLIC
                with schema_context(public_schema):
                    existing_user = User.objects.filter(
                        email__iexact=email,
                        is_active=True
                    ).first()

                    if existing_user:
                        return Response({
                            'status': 'error',
                            'message': 'User with this email already exists.'
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # 🔥 CREATE USER IN PUBLIC
                    user = User.objects.create_user(
                        email=email,
                        password=password,
                    )

                # # 🔥 STEP 2 — LINK USER TO CURRENT TENANT
                # current_tenant.add_user(user)

                # 🔥 STEP 3 — ASSIGN ROLE
                tenant_perm = user.usertenantpermissions
                tenant_perm.is_staff = True
                tenant_perm.is_superuser = True
                tenant_perm.save()

                # 🔥 STEP 4 — ADD SIDE MENU PERMISSIONS
                options_list_json = request.data.get("optionsList", "[]")

                try:
                    options_list = json.loads(options_list_json)
                except json.JSONDecodeError:
                    return Response({
                        'status': 'error',
                        'message': 'Invalid optionsList format.'
                    }, status=status.HTTP_400_BAD_REQUEST)

                for opt_id in options_list:
                    UserSideMenuPermission.objects.create(
                        usmp_user=user,
                        usmp_item_id=int(opt_id)
                    )

            return Response({
                'status': 'success',
                'message': 'Admin user created successfully.',
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error('Error adding admin user: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to add user. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)      
                 
    def update_admin_user(self, request):
        try:
            user_id = request.data.get("id")
            new_email = request.data.get("username")
            options_list_json = request.data.get("optionsList", "[]")

            if not user_id:
                return Response({
                    "status": "error",
                    "message": "User ID is required."
                }, status=status.HTTP_400_BAD_REQUEST)

            public_schema = get_public_schema_name()

            with transaction.atomic():

                # 🔥 STEP 1 — GET USER FROM PUBLIC
                with schema_context(public_schema):
                    user = User.objects.filter(id=user_id, is_active=True).first()

                    if not user:
                        return Response({
                            "status": "error",
                            "message": "User not found."
                        }, status=status.HTTP_404_NOT_FOUND)

                    # 🔥 STEP 2 — UPDATE EMAIL (IF PROVIDED)
                    if new_email:
                        # Check duplicate (excluding current user)
                        email_exists = User.objects.filter(
                            email__iexact=new_email
                        ).exclude(id=user.id).exists()

                        if email_exists:
                            return Response({
                                "status": "error",
                                "message": "Email already exists."
                            }, status=status.HTTP_400_BAD_REQUEST)

                        user.email = new_email
                        user.username = new_email if hasattr(user, "username") else user.email
                        user.save(update_fields=["email"])

                # 🔥 STEP 3 — HANDLE PERMISSIONS
                try:
                    options_list = json.loads(options_list_json)
                except json.JSONDecodeError:
                    return Response({
                        "status": "error",
                        "message": "Invalid optionsList format."
                    }, status=status.HTTP_400_BAD_REQUEST)

                # Delete old permissions
                UserSideMenuPermission.objects.filter(
                    usmp_user_id=user_id
                ).delete()

                # Bulk insert new permissions
                new_permissions = [
                    UserSideMenuPermission(
                        usmp_user_id=user_id,
                        usmp_item_id=int(opt_id)
                    )
                    for opt_id in options_list
                ]

                if new_permissions:
                    UserSideMenuPermission.objects.bulk_create(new_permissions)

            return Response({
                "status": "success",
                "message": "Admin user updated successfully."
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Error updating admin user: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Unable to update user. Please try again."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def reset_admin_password(self, request):
        try:
            user_id = request.data.get("id")
            encrypted_password = request.data.get("password")

            password = self.utility.decryptRSAString(encrypted_password)

            with schema_context(get_public_schema_name()):
                user = User.objects.get(id=user_id)

                user.set_password(password)
                user.save()

                # 🔥 Prevent logout
                update_session_auth_hash(request, user)

            return Response({
                "status": "success",
                "message": "Password updated successfully."
            })

        except Exception as e:
            return Response({
                "status": "error",
                "message": "Failed to update password."
            }, status=500)
    
    # def reset_admin_password(self, request):
    #     try:
    #         user_id = request.data.get("id")
    #         encrypted_password = request.data.get("password")

    #         if not user_id or not encrypted_password:
    #             return Response({
    #                 "status": "error",
    #                 "message": "User ID and password are required."
    #             }, status=status.HTTP_400_BAD_REQUEST)

    #         # 🔐 Decrypt Password
    #         try:
    #             new_password = self.utility.decryptRSAString(encrypted_password)
    #         except Exception:
    #             return Response({
    #                 "status": "error",
    #                 "message": "Invalid encrypted password."
    #             }, status=status.HTTP_400_BAD_REQUEST)

    #         public_schema = get_public_schema_name()

    #         with transaction.atomic():

    #             # 🔥 Switch to PUBLIC schema (Users live here)
    #             with schema_context(public_schema):
    #                 user = User.objects.filter(id=user_id, is_active=True).first()

    #                 if not user:
    #                     return Response({
    #                         "status": "error",
    #                         "message": "User not found."
    #                     }, status=status.HTTP_404_NOT_FOUND)

    #                 # 🔥 Set new password properly (hashing internally)
    #                 user.set_password(new_password)
    #                 user.save(update_fields=["password"])

    #         return Response({
    #             "status": "success",
    #             "message": "Password reset successfully."
    #         }, status=status.HTTP_200_OK)

    #     except Exception as e:
    #         logger.error("Error resetting password: %s", str(e), exc_info=True)
    #         return Response({
    #             "status": "error",
    #             "message": "Unable to reset password. Please try again."
    #         }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)         
            
    def delete_admin_user(self, request):
        try:
            user_id = request.data.get("id")

            if not user_id:
                return Response({
                    "status": "error",
                    "message": "User ID is required."
                }, status=status.HTTP_400_BAD_REQUEST)

            public_schema = get_public_schema_name()

            with transaction.atomic():
                with schema_context(public_schema):

                    user = User.objects.filter(
                        id=user_id,
                        is_active=True
                    ).first()

                    if not user:
                        return Response({
                            "status": "error",
                            "message": "User not found or already deleted."
                        }, status=status.HTTP_404_NOT_FOUND)

                    # 🚫 Prevent self delete
                    if request.user.id == user.id:
                        return Response({
                            "status": "error",
                            "message": "You cannot delete your own account."
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # 🚫 Protect root platform owner only
                    if user.is_superuser and user.email == "admin@evokemements.in":
                        return Response({
                            "status": "error",
                            "message": "Root Platform Admin cannot be deleted."
                        }, status=status.HTTP_403_FORBIDDEN)

                    # ✅ Soft delete
                    user.is_active = False
                    user.email = f"deleted_{user.id}_{user.email}"
                    user.save()

            return Response({
                "status": "success",
                "message": "User soft deleted successfully."
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Error deleting admin user: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Unable to delete user. Please try again."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR) 
            
class FirebaseServices:
    """
    Firebase Services
    Handles all Firebase-related operations: token management, notifications, etc.
    """
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
    
    def register_fcm_token(self, request):
       
        try:
            token = request.data.get('token', '').strip()
            device_type = request.data.get('device_type', 'web').lower()
            device_name = request.data.get('device_name', '').strip()
            
            # Validation
            if not token or len(token) < 20:
                return Response({
                    'status': 'error',
                    'message': 'Valid FCM token is required (minimum 20 characters)',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if device_type not in ['web', 'mobile', 'app']:
                return Response({
                    'status': 'error',
                    'message': f'Invalid device_type. Must be: web, mobile, or app',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create or update token
            fcm_token, created = FCMToken.objects.update_or_create(
                user=request.user,
                token=token,
                defaults={
                    'device_type': device_type,
                    'device_name': device_name or f'{device_type.capitalize()} Device',
                    'is_active': True
                }
            )
            
            action = 'registered' if created else 'updated'
            self.log.info(
                f"FCM token {action} for user {request.user.id} ({request.user.email}), "
                f"device: {device_name}, type: {device_type}"
            )
            
            return Response({
                'status': 'success',
                'message': f'Token {action} successfully',
                'data': {
                    'created': created,
                    'token_id': fcm_token.id,
                    'device_type': fcm_token.device_type,
                    'device_name': fcm_token.device_name
                }
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        
        except Exception as err:
            self.log.error(f"Error registering FCM token: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to register token',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def unregister_fcm_token(self, request):
        try:
            token = request.data.get('token', '').strip()
            
            if not token:
                return Response({
                    'status': 'error',
                    'message': 'Token is required',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Delete token
            deleted_count, _ = FCMToken.objects.filter(
                user=request.user,
                token=token
            ).delete()
            
            if deleted_count > 0:
                self.log.info(f"FCM token unregistered for user {request.user.id}")
                return Response({
                    'status': 'success',
                    'message': 'Token unregistered successfully',
                    'data': {
                        'deleted': True,
                        'deleted_count': deleted_count
                    }
                })
            else:
                return Response({
                    'status': 'error',
                    'message': 'Token not found for this user',
                }, status=status.HTTP_404_NOT_FOUND)
        
        except Exception as err:
            self.log.error(f"Error unregistering FCM token: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to unregister token',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def get_fcm_tokens(self, request):
        try:
            tokens = FCMToken.objects.filter(
                user=request.user,
                is_active=True
            ).values(
                'id',
                'token',
                'device_type',
                'device_name',
                'is_active',
                'created_at',
                'last_used'
            ).order_by('-last_used')
            
            tokens_list = list(tokens)
            
            self.log.debug(f"Retrieved {len(tokens_list)} active tokens for user {request.user.id}")
            
            return Response({
                'status': 'success',
                'data': {
                    'count': len(tokens_list),
                    'tokens': tokens_list
                }
            })
        
        except Exception as err:
            self.log.error(f"Error getting FCM tokens: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to retrieve tokens',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def deactivate_fcm_token(self, token):
        try:
            FCMToken.objects.filter(token=token).update(is_active=False)
            self.log.warning(f"Token deactivated (invalid): {token[:20]}...")
        except Exception as err:
            self.log.error(f"Error deactivating token: {str(err)}")
   
    def get_notification_history(self, request):
        try:
            limit = min(int(request.query_params.get('limit', 20)), 100)
            offset = int(request.query_params.get('offset', 0))
            unread_only = request.query_params.get('unread_only', 'false').lower() == 'true'
            
            query = NotificationLog.objects.filter(user=request.user)
            
            if unread_only:
                query = query.filter(read_at__isnull=True)
            
            total = query.count()
            notifications = query.order_by('-sent_at')[offset:offset + limit].values(
                'id',
                'title',
                'body',
                'notification_type',
                'sent_at',
                'read_at',
                'clicked_at'
            )
            
            notifications_list = list(notifications)
            
            self.log.debug(
                f"Retrieved notification history for user {request.user.id}: "
                f"{len(notifications_list)} of {total} total"
            )
            
            return Response({
                'status': 'success',
                'data': {
                    'total': total,
                    'limit': limit,
                    'offset': offset,
                    'count': len(notifications_list),
                    'notifications': notifications_list
                }
            })
        
        except ValueError as err:
            return Response({
                'status': 'error',
                'message': 'Invalid query parameters (limit/offset must be integers)',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as err:
            self.log.error(f"Error getting notification history: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to retrieve notification history',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def mark_notification_as_read(self, request):
        try:
            notification_id = request.data.get('notification_id')
            
            if not notification_id:
                return Response({
                    'status': 'error',
                    'message': 'notification_id is required',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                notification = NotificationLog.objects.get(
                    id=notification_id,
                    user=request.user
                )
            except NotificationLog.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Notification not found',
                }, status=status.HTTP_404_NOT_FOUND)
            
            if notification.read_at is None:
                notification.mark_as_read()
                self.log.debug(f"Notification {notification_id} marked as read")
            
            return Response({
                'status': 'success',
                'message': 'Notification marked as read',
                'data': {
                    'notification_id': notification.id,
                    'read_at': notification.read_at.isoformat() if notification.read_at else None
                }
            })
        
        except Exception as err:
            self.log.error(f"Error marking notification as read: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to mark notification as read',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def test_notification(self, request):
        try:
            title = request.data.get('title', 'Test Notification').strip()
            body = request.data.get('body', 'This is a test notification from EvomomentsFrame').strip()
            
            if not title or not body:
                return Response({
                    'status': 'error',
                    'message': 'title and body are required',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Send via Firebase service
            result = firebase_service.send_notification(
                user=request.user,
                title=title[:255],
                body=body[:1000],
                notification_type='system',
                data={'action': 'test', 'test': 'true'}
            )
            
            self.log.info(
                f"Test notification sent to user {request.user.id}: "
                f"{result['success']} success, {result['failed']} failed"
            )
            
            if result['success'] == 0 and result['tokens_sent'] == 0:
                return Response({
                    'status': 'warning',
                    'message': 'No active FCM tokens found for this user. Register a token first.',
                    'data': result
                }, status=status.HTTP_200_OK)
            
            return Response({
                'status': 'success',
                'message': 'Test notification sent successfully',
                'data': {
                    'sent': result['success'],
                    'failed': result['failed'],
                    'message_ids': result['message_ids'],
                    'errors': result['errors']
                }
            }, status=status.HTTP_200_OK)
        
        except Exception as err:
            self.log.error(f"Error sending test notification: {str(err)}", exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to send test notification',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def send_to_tenant_users(self, tenant, title, body, notification_type='system', 
                            exclude_user=None, data=None):
        try:
            from django_tenants.utils import get_tenant_model
            
            # Get users for this tenant
            TenantModel = get_tenant_model()
            
            # Adjust this based on how your UserProfile manages tenant users
            users = tenant.userprofile_set.all().values_list('user', flat=True)
            
            if exclude_user:
                users = users.exclude(id=exclude_user.id)
            
            # Get actual User objects
            from apps.users.models import User
            user_objects = User.objects.filter(id__in=users)
            
            # Send to each user
            results = []
            for user in user_objects:
                result = firebase_service.send_notification(
                    user=user,
                    title=title,
                    body=body,
                    notification_type=notification_type,
                    data=data,
                    tenant=tenant
                )
                results.append({
                    'user_id': user.id,
                    'user_email': user.email,
                    'result': result
                })
            
            # Summary
            total_success = sum(r['result']['success'] for r in results)
            total_failed = sum(r['result']['failed'] for r in results)
            
            self.log.info(
                f"Tenant notification sent to {len(user_objects)} users: "
                f"{total_success} success, {total_failed} failed"
            )
            
            return {
                'status': 'success',
                'total_users': len(user_objects),
                'total_success': total_success,
                'total_failed': total_failed,
                'results': results
            }
        
        except Exception as err:
            self.log.error(f"Error sending to tenant users: {str(err)}", exc_info=True)
            return {
                'status': 'error',
                'message': str(err)
            }
        
       