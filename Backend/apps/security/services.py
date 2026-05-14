# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from .models import *
from .serializers import *
from django.contrib.auth import get_user_model
from apps.users.serializers import *
from apps.tenants.models import *
from django_tenants.utils import get_tenant_model
from tenant_users.permissions.models import UserTenantPermissions
from apps.tenantsidemenu.models import *
from tenant_users.tenants.utils import get_current_tenant
from django.db import transaction
from django_tenants.utils import schema_context
from django.utils import timezone
from apps.tenants.models import TenantSubscription,TenantSubscriptionSnapshot
from django_tenants.utils import schema_context, get_public_schema_name
from apps.events.models import *
from django.db.models import Sum

logger = logging.getLogger(__name__)

class tanentUserServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)

    def all_users_table_data(self, request):
        try:
            # Remove pdb in production!
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            # Ordering
            ordering_idx = request.data.get('order[0][column]')
            if ordering_idx is not None:
                ordering_idx = int(ordering_idx)
                ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'id')
            else:
                ordering_col = 'id'

            ordering_dir = request.data.get('order[0][dir]', 'asc')

            User = get_user_model()
            TenantModel = get_tenant_model()  # This is safe and correct

            # Get the current tenant properly
            tenant_attr = getattr(request, 'tenant', None)
            if tenant_attr is None:
                raise ValueError("No tenant found on request")

            if isinstance(tenant_attr, str):
                current_tenant = TenantModel.objects.get(schema_name=tenant_attr)
            else:
                current_tenant = tenant_attr

            queryset = User.objects.all()
            total_count = queryset.count()
            filtered_count = queryset.count()

            # Apply ordering
            if ordering_col:
                if ordering_dir == 'desc':
                    ordering_col = f'-{ordering_col}'
                queryset = queryset.order_by(ordering_col)

            # Apply pagination
            queryset = queryset[start:start + length]

            # Serialize
            serializer = UserListSerializer(queryset, many=True)

            return Response({
                'draw': draw,
                'recordsTotal': total_count,
                'recordsFiltered': filtered_count,
                'data': serializer.data
            })

        except Exception as e:
            logger.error('Error in tenant users table data: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Internal server error.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
    def users_table_data(self, request):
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

            # IMPORTANT: This must be inside a tenant schema context!
            # Assuming this view is called under a tenant subdomain
            queryset = UserTenantPermissions.objects.all()
            
            if serch_username:
                queryset = queryset.filter(profile__email__icontains=serch_username)
                
            if serch_fromdate:
                queryset = queryset.filter(created_at__gte =serch_fromdate)
                
            if serch_todate:
                queryset = queryset.filter(created_at__lte=serch_todate)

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

            serializer = UserTenantPermissionsSerializer(queryset, many=True)
            
            result_dict = []
            
            for user_data in serializer.data:
                user_id = user_data['user']['id']
                user_instance = User.objects.get(id=user_id)
                enabled_opts = TenantUserSideMenuPermission.objects.filter(perm_user=user_instance).count()
                options = TenantUserSideMenuPermission.objects.filter(perm_user=user_instance).values_list('perm_item', flat=True)
                total_opts = TenantSideMenuItem.objects.filter(item_status='AC').count()
               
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
            
    def add_tenant_user(self, request):
        try:

            email = request.data.get('username')  # You're using 'username' field for email
            password = request.data.get('password')  # Encrypted password

            password = self.utility.decryptRSAString(password)

            if not email:
                return Response({
                    'status': 'error',
                    'message': 'Email is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get the current tenant (automatically set by TenantMainMiddleware)
            current_tenant = get_current_tenant()
            
            if not current_tenant:
                return Response({
                    'status': 'error',
                    'message': 'No tenant context found.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Prevent adding users directly in public schema
            if current_tenant.schema_name == 'public':
                return Response({
                    'status': 'error',
                    'message': 'Cannot add users directly to public schema.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # === FULL ATOMIC TRANSACTION: Everything or nothing ===
            with transaction.atomic():
                # Step 1: Create or check user in PUBLIC schema (isolated atomic block)
                user = None
                with schema_context('public'):
                    with transaction.atomic():  # Separate atomic for public schema safety
                        user = User.objects.filter(email__iexact=email).first()

                        if user:
                            return Response({
                                'status': 'error',
                                'message': 'This email is already registered. User already exists.'
                            }, status=status.HTTP_400_BAD_REQUEST)

                        if not password:
                            return Response({
                                'status': 'error',
                                'message': 'Password is required to create a new user.'
                            }, status=status.HTTP_400_BAD_REQUEST)

                        user = User.objects.create_user(
                            email=email,
                            password=password,
                        )
                        user.is_verified = True
                        user.save()

                # Now user is guaranteed to exist in public schema
                is_superuser = True
                is_staff = True

                # Step 2: Add user to current tenant (creates UserTenantPermissions in tenant schema)
                current_tenant.add_user(
                    user,
                    is_superuser=is_superuser,
                    is_staff=is_staff,
                )

                # Step 3: Create side menu permissions in current tenant schema
                options_list = json.loads(request.data.get("optionsList", "[]"))
               
                for copt_id in options_list:
                    copt_id = int(copt_id)
                    TenantUserSideMenuPermission.objects.create(
                        perm_user=user,          # ← Use User instance (ForeignKey)
                        perm_item_id=copt_id     # ← ForeignKey to TenantSideMenuItem
                    )

            # === If we reach here → everything succeeded → commit happens automatically ===
            return Response({
                'status': 'success',
                'message': 'Add user successfully.',
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error('Error in add tenant users table data: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to add user please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    def update_tenant_user(self, request):
        try:
            
            user_id = request.data.get('id')           # Existing user ID (global)
            email = request.data.get('username')       # New or same email

            if not user_id:
                return Response({
                    'status': 'error',
                    'message': 'User ID is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if not email:
                return Response({
                    'status': 'error',
                    'message': 'Email is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            current_tenant = get_current_tenant()
            if not current_tenant:
                return Response({
                    'status': 'error',
                    'message': 'No tenant context found.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if current_tenant.schema_name == 'public':
                return Response({
                    'status': 'error',
                    'message': 'Cannot update users in public schema.'
                }, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                # Step 1: Fetch the existing user from public schema using ID
                with schema_context('public'):
                    try:
                        user = User.objects.get(id=user_id)
                    except User.DoesNotExist:
                        return Response({
                            'status': 'error',
                            'message': 'User not found.'
                        }, status=status.HTTP_404_NOT_FOUND)

                    # Step 2: Check if new email is already taken by another user
                    if user.email.lower() != email.lower():
                        if User.objects.filter(email__iexact=email).exclude(id=user_id).exists():
                            return Response({
                                'status': 'error',
                                'message': 'This email is already used by another account.'
                            }, status=status.HTTP_400_BAD_REQUEST)

                        # Update email if changed
                        user.email = email
                        user.save()

                # Step 3: Clear old side menu permissions in current tenant
                TenantUserSideMenuPermission.objects.filter(perm_user=user).delete()

                # Step 4: Assign new permissions
                options_list = json.loads(request.data.get("optionsList", "[]"))

                for copt_id in options_list:
                    copt_id = int(copt_id)
                    TenantUserSideMenuPermission.objects.get_or_create(
                        perm_user=user,
                        perm_item_id=copt_id
                    )

            return Response({
                'status': 'success',
                'message': 'User updated successfully.',
                'data': {
                    'user_id': user.id,
                    'email': user.email,
                    'tenant': current_tenant.schema_name
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error('Error in update_tenant_user: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to update user. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    def delete_tenant_user(self, request, deleted_by_user):
        try:
            user_id = request.data.get('id')  # Global user ID to delete

            if not user_id:
                return Response({
                    'status': 'error',
                    'message': 'User ID is required.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get the current tenant
            current_tenant = get_current_tenant()
            if not current_tenant:
                return Response({
                    'status': 'error',
                    'message': 'No tenant context found.'
                }, status=status.HTTP_400_BAD_REQUEST)

            if current_tenant.schema_name == 'public':
                return Response({
                    'status': 'error',
                    'message': 'Cannot delete users directly in public schema.'
                }, status=status.HTTP_400_BAD_REQUEST)

            # === FULL ATOMIC TRANSACTION: Everything or nothing ===
            with transaction.atomic():
                # Step 1: Fetch the target user from public schema
                user = None
                with schema_context('public'):
                    try:
                        user = User.objects.get(id=user_id)
                    except User.DoesNotExist:
                        return Response({
                            'status': 'error',
                            'message': 'User not found.'
                        }, status=status.HTTP_404_NOT_FOUND)

                    # Prevent deleting already soft-deleted users
                    if user.is_deleted:
                        return Response({
                            'status': 'error',
                            'message': 'User is already deleted.'
                        }, status=status.HTTP_400_BAD_REQUEST)

                    # Optional: Prevent self-deletion (uncomment if needed)
                    # if user.id == deleted_by_user.id:
                    #     return Response({
                    #         'status': 'error',
                    #         'message': 'You cannot delete your own account.'
                    #     }, status=status.HTTP_400_BAD_REQUEST)

                    # Perform soft delete
                    user.is_deleted = True
                    user.deleted_at = timezone.now()
                    user.deleted_by = deleted_by_user  # ← Automatically from session
                    user.save()

                # Step 2: Clean up tenant-specific data
                TenantUserSideMenuPermission.objects.filter(perm_user=user).delete()

                # Step 3: Revoke tenant access (removes UserTenantPermissions entry)
                current_tenant.remove_user(user)

            # === Success ===
            return Response({
                'status': 'success',
                'message': 'User deleted successfully.',
                'data': {
                    'user_id': user.id,
                    'email': user.email,
                    'deleted_at': user.deleted_at.isoformat(),
                    'deleted_by': deleted_by_user.email
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error('Error in delete_tenant_user: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to delete user. Please try again.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    def change_password(self, request):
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
            
            
class tanentSubscriptionServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
    
    def subscriptions_tabledata(self, request):
        try:
            tenant = request.tenant

            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'created_at')
            ordering_dir = request.data.get('order[0][dir]', 'desc')

            # 🔍 SEARCH FIELDS
            search_package_name = request.data.get('columns[0][search][value]')
            search_price = request.data.get('columns[1][search][value]')
            search_max_events = request.data.get('columns[2][search][value]')
            search_storage = request.data.get('columns[4][search][value]')
            search_max_photos = request.data.get('columns[5][search][value]')
            search_max_users = request.data.get('columns[6][search][value]')
            search_from_date = request.data.get('columns[7][search][value]')
            search_to_date = request.data.get('columns[8][search][value]')
            search_payment_gateway = request.data.get('columns[9][search][value]')
            search_status = request.data.get('columns[10][search][value]')

            # -------------------------
            # PUBLIC SCHEMA → SUBSCRIPTIONS
            # -------------------------
            with schema_context(get_public_schema_name()):

                queryset = TenantSubscription.objects.filter(
                    tenant_id=tenant.id
                ).select_related(
                    "snapshot",
                    "package",
                    "payment"
                )

                if search_package_name:
                    queryset = queryset.filter(snapshot__package_name__icontains=search_package_name)

                if search_price:
                    queryset = queryset.filter(snapshot__price__gte=search_price)

                if search_max_events:
                    queryset = queryset.filter(snapshot__max_events__gte=search_max_events)

                if search_storage:
                    queryset = queryset.filter(snapshot__max_storage_gb__gte=search_storage)

                if search_max_photos:
                    queryset = queryset.filter(snapshot__max_photos__gte=search_max_photos)

                if search_max_users:
                    queryset = queryset.filter(snapshot__max_users_per_event__gte=search_max_users)

                if search_from_date:
                    queryset = queryset.filter(start_date__date__gte=search_from_date)

                if search_to_date:
                    queryset = queryset.filter(end_date__date__lte=search_to_date)

                if search_payment_gateway:
                    queryset = queryset.filter(payment__gateway=search_payment_gateway)

                if search_status:
                    queryset = queryset.filter(status=search_status)

                total_count = TenantSubscription.objects.filter(
                    tenant_id=tenant.id
                ).count()

                filtered_count = queryset.count()

                # SAFE ORDERING MAP
                ORDERABLE_FIELDS = {
                    "package_name": "snapshot__package_name",
                    "price": "snapshot__price",
                    "start_date": "start_date",
                    "end_date": "end_date",
                    "status": "status",
                    "created_at": "created_at"
                }

                ordering_col = ORDERABLE_FIELDS.get(ordering_col, "created_at")

                if ordering_dir == "asc":
                    queryset = queryset.order_by(ordering_col)
                else:
                    queryset = queryset.order_by("-" + ordering_col)

                queryset = queryset[start:start + length]

            # -------------------------
            # TENANT SCHEMA → USAGE
            # -------------------------
            with schema_context(tenant.schema_name):

                events_qs = Events.objects.all()
                photos_qs = Photos.objects.all()
                admin_users_qs = UserTenantPermissions.objects.all()
                registered_users_qs = EventUser.objects.all()

                events_used = events_qs.count()
                photos_used = photos_qs.count()
                admin_users_used = admin_users_qs.count()
                registered_users_used = registered_users_qs.count()

                # NOTE: field name says gb — adjust if actually bytes
                storage_sum = events_qs.aggregate(
                    total=Sum('evnt_storage_used_gb')
                )['total'] or 0

                # Normalize to float for safe math + JSON
                storage_used_gb = float(storage_sum)

            # -------------------------
            # HELPERS
            # -------------------------
            def build_usage(used, limit):
                if limit is None:
                    return {
                        "used": used,
                        "limit": None,
                        "remaining": None
                    }
                limit = float(limit)
                return {
                    "used": used,
                    "limit": limit,
                    "remaining": max(limit - used, 0)
                }

            # -------------------------
            # BUILD RESPONSE
            # -------------------------
            data = []

            for sub in queryset:
                snapshot = getattr(sub, "snapshot", None)

                limit_storage = float(snapshot.max_storage_gb) if snapshot and snapshot.max_storage_gb else None

                usage = {
                    "events": build_usage(events_used, snapshot.max_events if snapshot else None),
                    "photos": build_usage(photos_used, snapshot.max_photos if snapshot else None),
                    "admin_users": build_usage(admin_users_used, snapshot.max_admin_users if snapshot else None),
                    "registered_users": build_usage(registered_users_used, None),
                    "storage": {
                        "used_gb": round(storage_used_gb, 2),
                        "limit_gb": limit_storage,
                        "remaining_gb": (
                            round(limit_storage - storage_used_gb, 2)
                            if limit_storage is not None else None
                        )
                    }
                }

                row = TenantSubscriptionSerializer(sub).data
                row["usage"] = usage
                data.append(row)

            return Response({
                "recordsFiltered": filtered_count,
                "recordsTotal": total_count,
                "draw": draw,
                "data": data
            })

        except Exception as e:
            logger.error("Tenant subscription table error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Internal server error",
                "dev": str(e)
            }, status=500)
    
    # def subscriptions_tabledata(self, request):
    #     try:
    #         tenant = request.tenant

    #         draw = int(request.data.get('draw', 1))
    #         start = int(request.data.get('start', 0))
    #         length = int(request.data.get('length', 10))

    #         ordering_idx = int(request.data.get('order[0][column]', 0))
    #         ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'created_at')
    #         ordering_dir = request.data.get('order[0][dir]', 'desc')

    #         # 🔍 SEARCH FIELDS
    #         search_package_name = request.data.get('columns[0][search][value]')
    #         search_price = request.data.get('columns[1][search][value]')
    #         search_max_events = request.data.get('columns[2][search][value]')
    #         search_storage = request.data.get('columns[4][search][value]')
    #         search_max_photos = request.data.get('columns[5][search][value]')
    #         search_max_users = request.data.get('columns[6][search][value]')
    #         search_from_date = request.data.get('columns[7][search][value]')
    #         search_to_date = request.data.get('columns[8][search][value]')
    #         search_payment_gateway = request.data.get('columns[9][search][value]')
    #         search_status = request.data.get('columns[10][search][value]')

    #         # -------------------------
    #         # PUBLIC SCHEMA → SUBSCRIPTIONS
    #         # -------------------------
    #         with schema_context(get_public_schema_name()):

    #             queryset = TenantSubscription.objects.filter(
    #                 tenant_id=tenant.id
    #             ).select_related(
    #                 "snapshot",
    #                 "package",
    #                 "payment"
    #             )

    #             if search_package_name:
    #                 queryset = queryset.filter(snapshot__package_name__icontains=search_package_name)

    #             if search_price:
    #                 queryset = queryset.filter(snapshot__price__gte=search_price)

    #             if search_max_events:
    #                 queryset = queryset.filter(snapshot__max_events__gte=search_max_events)

    #             if search_storage:
    #                 queryset = queryset.filter(snapshot__max_storage_gb__gte=search_storage)

    #             if search_max_photos:
    #                 queryset = queryset.filter(snapshot__max_photos__gte=search_max_photos)

    #             if search_max_users:
    #                 queryset = queryset.filter(snapshot__max_users_per_event__gte=search_max_users)

    #             if search_from_date:
    #                 queryset = queryset.filter(start_date__date__gte=search_from_date)

    #             if search_to_date:
    #                 queryset = queryset.filter(end_date__date__lte=search_to_date)

    #             if search_payment_gateway:
    #                 queryset = queryset.filter(payment__gateway=search_payment_gateway)

    #             if search_status:
    #                 queryset = queryset.filter(status=search_status)

    #             total_count = TenantSubscription.objects.filter(
    #                 tenant_id=tenant.id
    #             ).count()

    #             filtered_count = queryset.count()

    #             # SAFE ORDERING MAP
    #             ORDERABLE_FIELDS = {
    #                 "package_name": "snapshot__package_name",
    #                 "price": "snapshot__price",
    #                 "start_date": "start_date",
    #                 "end_date": "end_date",
    #                 "status": "status",
    #                 "created_at": "created_at"
    #             }

    #             ordering_col = ORDERABLE_FIELDS.get(ordering_col, "created_at")

    #             if ordering_dir == "asc":
    #                 queryset = queryset.order_by(ordering_col)
    #             else:
    #                 queryset = queryset.order_by("-" + ordering_col)

    #             queryset = queryset[start:start + length]

    #         # -------------------------
    #         # TENANT SCHEMA → USAGE
    #         # -------------------------
    #         with schema_context(tenant.schema_name):

    #             events_qs = Events.objects.all()
    #             photos_qs = Photos.objects.all()
    #             admin_users_qs = UserTenantPermissions.objects.all()
    #             registered_users_qs = EventUser.objects.all()

    #             events_used = events_qs.count()
    #             photos_used = photos_qs.count()
    #             admin_users_used = admin_users_qs.count()
    #             registered_users_used = registered_users_qs.count()

    #             storage_used_bytes = events_qs.aggregate(
    #                 total=Sum('evnt_storage_used_gb')
    #             )['total'] or 0

    #             storage_used_gb = self.utility.bytes_to_gb(storage_used_bytes)

    #         # -------------------------
    #         # BUILD RESPONSE
    #         # -------------------------
    #         def build_usage(used, limit):
    #             if limit is None:
    #                 return {
    #                     "used": used,
    #                     "limit": None,
    #                     "remaining": None
    #                 }
    #             return {
    #                 "used": used,
    #                 "limit": limit,
    #                 "remaining": max(limit - used, 0)
    #             }

    #         data = []
    #         for sub in queryset:
    #             snapshot = getattr(sub, "snapshot", None)

    #             usage = {
    #                 "events": build_usage(events_used, snapshot.max_events if snapshot else None),
    #                 "photos": build_usage(photos_used, snapshot.max_photos if snapshot else None),
    #                 "admin_users": build_usage(admin_users_used, snapshot.max_admin_users if snapshot else None),
    #                 "registered_users": build_usage(registered_users_used, None),
    #                 "storage": {
    #                     "used_gb": round(storage_used_gb, 2),
    #                     "limit_gb": float(snapshot.max_storage_gb) if snapshot and snapshot.max_storage_gb else None,
    #                     "remaining_gb": (
    #                         round(float(snapshot.max_storage_gb) - storage_used_gb, 2)
    #                         if snapshot and snapshot.max_storage_gb else None
    #                     )
    #                 }
    #             }

    #             row = TenantSubscriptionSerializer(sub).data
    #             row["usage"] = usage
    #             data.append(row)

    #         return Response({
    #             "recordsFiltered": filtered_count,
    #             "recordsTotal": total_count,
    #             "draw": draw,
    #             "data": data
    #         })

    #     except Exception as e:
    #         logger.error("Tenant subscription table error: %s", str(e), exc_info=True)
    #         return Response({
    #             "status": "error",
    #             "message": "Internal server error",
    #             "dev": str(e)
    #         }, status=500)    
    
    