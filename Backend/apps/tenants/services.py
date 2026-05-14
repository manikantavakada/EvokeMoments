# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from .models import *
from .serializers import *
from django.db import transaction
from apps.utility.payments.factory import get_payment_gateway
from django_tenants.utils import schema_context
from django.conf import settings
import secrets
import string
from apps.utility.emailservice import EmailService
from public.constants import DEFAULT_TANENT_MENU
from apps.tenantsidemenu.models import *
from django.utils.timezone import now
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from apps.utility.websitejwtservice import TenantJWTService
from .tasks import *
logger = logging.getLogger(__name__)

def get_gateway_instance(gateway_code):
    config = PaymentGatewayConfig.objects.get(
        pgty_gateway__pygw_code=gateway_code,
        pgty_status="AC"
    )
    return get_payment_gateway(gateway_code, config), config

def create_default_tenant_sidebar(owner):
    """
    Creates default sidebar categories, items
    and assigns all items to the owner
    """
    order = 1

    for entry in DEFAULT_TANENT_MENU:

        # 🔹 CASE 1: CATEGORY WITH SUBMENU
        if 'subMenu' in entry:
            category = TenantSideMenuCategory.objects.create(
                cat_code=entry['code'],
                cat_name=entry['name'],
                cat_actv_icon=entry.get('icon', ''),
                cat_inct_icon=entry.get('inct_icon', ''),
                cat_order=order
            )

            item_order = 1
            for item in entry['subMenu']:
                menu_item = TenantSideMenuItem.objects.create(
                    item_code=item['code'],
                    item_name=item['name'],
                    item_category=category,
                    item_url_name=item.get('link'),
                    item_actv_icon=item.get('icon', ''),
                    item_inct_icon=item.get('inct_icon', ''),
                    item_order=item_order
                )

                TenantUserSideMenuPermission.objects.create(
                    perm_user=owner,
                    perm_item=menu_item
                )

                item_order += 1

        # 🔹 CASE 2: DIRECT MENU ITEM (NO CATEGORY)
        else:
            menu_item = TenantSideMenuItem.objects.create(
                item_code=entry['code'],
                item_name=entry['name'],
                item_category=None,  # 👈 key point
                item_url_name=entry.get('link'),
                item_actv_icon=entry.get('icon', ''),
                item_inct_icon=entry.get('inct_icon', ''),
                item_order=order
            )

            TenantUserSideMenuPermission.objects.create(
                perm_user=owner,
                perm_item=menu_item
            )

        order += 1

class packagesServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
     
    def add_package(self, request):
        try:
            user = request.user
            data = request.data
            features_raw = data.get("features", "[]")
            features = json.loads(features_raw)

            with transaction.atomic():
                package = Package.objects.create(
                    pckg_name=data["pckg_name"],
                    pckg_description=data.get("pckg_description", ""),
                    pckg_price=data["pckg_price"],
                    pckg_currency=data.get("pckg_currency", "INR"),
                    pckg_created_by=user
                )
                
                if features:
                    feature_objs = Feature.objects.filter(fetr_id__in=features)

                    PackageFeature.objects.bulk_create([
                        PackageFeature(
                            pcft_pckg_id=package,
                            pcft_fetr_id=feature
                        )
                        for feature in feature_objs
                    ])


                PackageLimit.objects.create(
                    pcgl_pckg_id=package,
                    pcgl_max_events=data.get("pcgl_max_events"),
                    pcgl_validity_months=data.get("pcgl_validity_months"),
                    pcgl_max_storage_gb=data.get("pcgl_max_storage_gb"),
                    pcgl_max_photos=data.get("pcgl_max_photos"),
                    pcgl_max_users_per_event=data.get("pcgl_max_users_per_event"),
                    pcgl_max_admin_users = data.get("pcgl_max_admin_users"),
                    pcgl_require_mobile_verification=data.get(
                        "pcgl_require_mobile_verification", True
                    ),
                )

            return Response(
                {"status": "success", "message": "Package created successfully"},
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            logger.error("Add package error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
                
    def update_package(self, request):
        try:
            user = request.user
            data = request.data

            package = Package.objects.get(pckg_id = data.get("pckg_id"))

            # audit trail
            package.pckg_last_updated_by = user
            package.pckg_description = data.get("pckg_description", package.pckg_description)
            package.pckg_price = data.get("pckg_price", package.pckg_price)
            package.pckg_currency = data.get("pckg_currency", package.pckg_currency)
            package.save()

            limit = PackageLimit.objects.get(pcgl_pckg_id=package)

            limit.pcgl_max_events = data.get("pcgl_max_events", limit.pcgl_max_events)
            limit.pcgl_validity_months = data.get("pcgl_validity_months", limit.pcgl_validity_months)
            limit.pcgl_max_storage_gb = data.get("pcgl_max_storage_gb", limit.pcgl_max_storage_gb)
            limit.pcgl_max_photos = data.get("pcgl_max_photos", limit.pcgl_max_photos)
            limit.pcgl_max_users_per_event = data.get(
                "pcgl_max_users_per_event", limit.pcgl_max_users_per_event
            )
            limit.pcgl_max_admin_users = data.get(
                "pcgl_max_admin_users", limit.pcgl_max_admin_users
            )
            
            limit.pcgl_require_mobile_verification = data.get(
                "pcgl_require_mobile_verification", limit.pcgl_require_mobile_verification
            )
            limit.save()
            
            features_raw = data.get("features", "[]")
            features = json.loads(features_raw)
            
            if features is not None:
                PackageFeature.objects.filter(pcft_package=package).delete()

                feature_objs = Feature.objects.filter(fetr_id__in=features)

                PackageFeature.objects.bulk_create([
                    PackageFeature(
                        pcft_pckg_id=package,
                        pcft_fetr_id=feature
                    )
                    for feature in feature_objs
                ])

            return Response(
                {"status": "success", "message": "Package updated successfully"},
                status=status.HTTP_200_OK
            )

        except Package.DoesNotExist:
            return Response(
                {"status": "error", "message": "Package not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception:
            logger.error("Update package error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
             
            
    def change_package_status(self, request):
        try:
            user = request.user
            package_id = request.data.get("pckg_id")
            new_status = request.data.get("status")  # AC / NA / DL

            if new_status not in ["AC", "NA", "DL"]:
                return Response(
                    {"status": "error", "message": "Invalid status"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            package = Package.objects.get(pckg_id=package_id)

            package.pckg_status = new_status
            package.pckg_last_updated_by = user
            package.save()

            return Response(
                {"status": "success", "message": "Package status updated"},
                status=status.HTTP_200_OK
            )

        except Package.DoesNotExist:
            return Response(
                {"status": "error", "message": "Package not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception:
            logger.error("Change status error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def package_tabledata(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'pckg_id')
            ordering_dir = request.data.get('order[0][dir]', 'desc')
            
            search_name = request.data.get('columns[0][search][value]')
            search_price = request.data.get('columns[1][search][value]')
            search_max_events = request.data.get('columns[2][search][value]')
            search_validity_months = request.data.get('columns[3][search][value]')
            search_max_storage_gb = request.data.get('columns[4][search][value]')
            search_max_photos = request.data.get('columns[5][search][value]')
            search_max_users = request.data.get('columns[6][search][value]')
    
            search_from_date = request.data.get('columns[7][search][value]')
            search_to_date = request.data.get('columns[8][search][value]')
            
            search_payment_type = request.data.get('columns[9][search][value]')
            search_status = request.data.get('columns[10][search][value]')
            
            queryset = Package.objects.exclude(pckg_status='DL')
            
            if search_name:
                queryset = queryset.filter(pckg_name__icontains=search_name)
                
            if search_price:
                queryset = queryset.filter(pckg_price__gte=search_price)
            
            if search_payment_type:
                queryset = queryset.filter(pckg_currency=search_payment_type)
                
            if search_status:
                queryset = queryset.filter(pckg_status=search_status)

            # ------------------------
            # PackageLimit filters
            # ------------------------
            if search_max_events:
                queryset = queryset.filter(limits__pcgl_max_events__gte=search_max_events)

            if search_validity_months:
                queryset = queryset.filter(limits__pcgl_validity_months__gte=search_validity_months)

            if search_max_storage_gb:
                queryset = queryset.filter(limits__pcgl_max_storage_gb__gte=search_max_storage_gb)

            if search_max_photos:
                queryset = queryset.filter(limits__pcgl_max_photos__gte=search_max_photos)

            if search_max_users:
                queryset = queryset.filter(limits__pcgl_max_users_per_event__gte=search_max_users)
            
            if search_from_date:
                queryset = queryset.filter(pckg_created_by__gte=search_max_users)
                
            if search_to_date:
                queryset = queryset.filter(pckg_created_by__lte=search_max_users)
                
                    
            # Count of all records
            total_count = Package.objects.exclude(pckg_status='DL').count()
            
            # Count of filtered records
            filtered_count = queryset.count()

            # Apply ordering
            if ordering_dir == 'desc':
                queryset = queryset.order_by(ordering_col)
            else:
                queryset = queryset.order_by('-' + ordering_col)

            # Paginate the queryset
            queryset = queryset[start:start + length]

            serializer = PackageSerializer(queryset, many=True)

            return Response({
                'recordsFiltered': filtered_count,
                'recordsTotal': total_count,
                'draw': draw,
                'data': serializer.data
            })

        except Exception as e:
            logger.error('Error in packages table data POST method: %s', str(e), exc_info=True)
            return Response({'status': ResStatus.error.value, 'message': 'Internal server error.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def tanent_signup_tabledata(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'created_at')
            ordering_dir = request.data.get('order[0][dir]', 'desc')

            # Search filters
            search_email = request.data.get('columns[0][search][value]')
            search_company = request.data.get('columns[1][search][value]')
            search_subdomain = request.data.get('columns[2][search][value]')
            search_package = request.data.get('columns[3][search][value]')
            search_status = request.data.get('columns[4][search][value]')
            search_from_date = request.data.get('columns[5][search][value]')
            search_to_date = request.data.get('columns[6][search][value]')

            # -----------------------------------
            # BASE QUERYSET
            # ONLY PAYMENT COMPLETED SIGNUPS
            # -----------------------------------
            queryset = (
                TenantSignup.objects
                .select_related("package", "tenant")
                .filter(status="ACTIVE")   # 🔥 PAYMENT COMPLETED CONDITION
            )

            # -----------------------------------
            # Filters
            # -----------------------------------
            if search_email:
                queryset = queryset.filter(email__icontains=search_email)

            if search_company:
                queryset = queryset.filter(company_name__icontains=search_company)

            if search_subdomain:
                queryset = queryset.filter(subdomain__icontains=search_subdomain)

            if search_package:
                queryset = queryset.filter(package__pckg_name__icontains=search_package)

            if search_status:
                queryset = queryset.filter(status=search_status)

            if search_from_date:
                queryset = queryset.filter(created_at__date__gte=search_from_date)

            if search_to_date:
                queryset = queryset.filter(created_at__date__lte=search_to_date)

            # -----------------------------------
            # Counts
            # -----------------------------------
            total_count = TenantSignup.objects.filter(status="ACTIVE").count()
            filtered_count = queryset.count()

            # -----------------------------------
            # Ordering
            # -----------------------------------
            if ordering_dir == 'asc':
                queryset = queryset.order_by(ordering_col)
            else:
                queryset = queryset.order_by(f"-{ordering_col}")

            # -----------------------------------
            # Pagination
            # -----------------------------------
            queryset = queryset[start:start + length]

            serializer = TenantSignupSerializer(queryset, many=True)

            return Response({
                "draw": draw,
                "recordsTotal": total_count,
                "recordsFiltered": filtered_count,
                "data": serializer.data
            })

        except Exception as e:
            logger.error("Error in tenant signup table API", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def tanent_signup_leads_tabledata(self, request):
        try:
            draw = int(request.data.get("draw", 1))
            start = int(request.data.get("start", 0))
            length = int(request.data.get("length", 10))

            ordering_idx = int(request.data.get("order[0][column]", 0))
            ordering_col = request.data.get(
                f"columns[{ordering_idx}][data]", "created_at"
            )
            ordering_dir = request.data.get("order[0][dir]", "desc")

            # Filters
            search_companyname = request.data.get("columns[0][search][value]")
            search_subdomain = request.data.get("columns[1][search][value]")
            search_phone = request.data.get("columns[2][search][value]")
            search_email = request.data.get("columns[3][search][value]")
            search_package = request.data.get("columns[4][search][value]")
            from_date = request.data.get("columns[5][search][value]")
            to_date = request.data.get("columns[6][search][value]")
            search_status = request.data.get("columns[7][search][value]")
    
            # -----------------------------------
            # BASE QUERYSET (LEADS ONLY)
            # -----------------------------------
            queryset = (
                TenantSignup.objects
                .filter(
                    status__in=[
                        "INITIATED",
                        "PAYMENT_PENDING",
                        "FAILED",
                        "EXPIRED",
                    ]
                )
            )

            # -----------------------------------
            # Filters
            # -----------------------------------
            if search_companyname:
                queryset = queryset.filter(company_name__icontains=search_companyname)
            
            if search_email:
                queryset = queryset.filter(email__icontains=search_email)
            
            if search_phone:
                queryset = queryset.filter(phone__icontains=search_phone)
            
            if search_subdomain:
                queryset = queryset.filter(subdomain__icontains=search_subdomain)

            if search_package:
                queryset = queryset.filter(package__pckg_id=search_package)

            if from_date:
                queryset = queryset.filter(created_at__date__gte=from_date)

            if to_date:
                queryset = queryset.filter(created_at__date__lte=to_date)
                
            if search_status:
                queryset = queryset.filter(status=search_status)

            # -----------------------------------
            # Counts
            # -----------------------------------
            total_count = TenantSignup.objects.filter(
                status__in=[
                    "INITIATED",
                    "PAYMENT_PENDING",
                    "FAILED",
                    "EXPIRED",
                ]
            ).count()

            filtered_count = queryset.count()

            # -----------------------------------
            # Ordering
            # -----------------------------------
            if ordering_dir == "asc":
                queryset = queryset.order_by(ordering_col)
            else:
                queryset = queryset.order_by(f"-{ordering_col}")

            # -----------------------------------
            # Pagination
            # -----------------------------------
            queryset = queryset[start:start + length]

            serializer = TenantSignupSerializer(queryset, many=True)

            return Response({
                "draw": draw,
                "recordsTotal": total_count,
                "recordsFiltered": filtered_count,
                "data": serializer.data
            })

        except Exception as e:
            logger.error("Tenant signup leads API error", exc_info=True)
            return Response(
                {"message": "Internal server error", 'status':"error", "dev":str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class frontEndPackagesServices:
    
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
        
    def get_package(self, request):
        try:
            search_name = request.data.get('name')
            search_price = request.data.get('price')
            search_max_events = request.data.get('max_events')
            search_validity_months = request.data.get('validity_months')
            search_max_storage_gb = request.data.get('max_storage_gb')
            search_max_photos = request.data.get('max_photos')
            search_max_users = request.data.get('max_users')
    
            search_from_date = request.data.get('from_date')
            search_to_date = request.data.get('to_date')
            
            search_payment_type = request.data.get('payment_type')
            search_status = request.data.get('status')
            
            queryset = Package.objects.filter(pckg_status ='AC').exclude(pckg_status='DL')
            
            if search_name:
                queryset = queryset.filter(pckg_name__icontains=search_name)
                
            if search_price:
                queryset = queryset.filter(pckg_price__gte=search_price)
            
            if search_payment_type:
                queryset = queryset.filter(pckg_currency=search_payment_type)
                
            if search_status:
                queryset = queryset.filter(pckg_status=search_status)

            # ------------------------
            # PackageLimit filters
            # ------------------------
            if search_max_events:
                queryset = queryset.filter(limits__pcgl_max_events__gte=search_max_events)

            if search_validity_months:
                queryset = queryset.filter(limits__pcgl_validity_months__gte=search_validity_months)

            if search_max_storage_gb:
                queryset = queryset.filter(limits__pcgl_max_storage_gb__gte=search_max_storage_gb)

            if search_max_photos:
                queryset = queryset.filter(limits__pcgl_max_photos__gte=search_max_photos)

            if search_max_users:
                queryset = queryset.filter(limits__pcgl_max_users_per_event__gte=search_max_users)
            
            if search_from_date:
                queryset = queryset.filter(pckg_created_by__gte=search_max_users)
                
            if search_to_date:
                queryset = queryset.filter(pckg_created_by__lte=search_max_users)
                
                    
            # Count of all records
            total_count = Package.objects.exclude(pckg_status='DL').count()
            
            # Count of filtered records
            filtered_count = queryset.count()

            serializer = PackageSerializer(queryset, many=True)

            return Response({
                'status':'success',
                'recordsFiltered': filtered_count,
                'recordsTotal': total_count,
                'data': serializer.data,
                'message':'Get packages successfully.'
            })

        except Exception as e:
            logger.error('Error in packages table data POST method: %s', str(e), exc_info=True)
            return Response({'status': ResStatus.error.value, 'message': 'Internal server error.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def get_active_payment_gateways(self, request):
        try:
            
            queryset = PaymentGatewayConfig.objects.filter(
                pgty_status="AC"
            ).select_related("pgty_gateway")

            serializer = PaymentGatewayConfigSerializer(queryset, many=True)

            return Response({
                "message": "Active payment gateways",
                "status": "success",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(
                "Error fetching active payment gateways: %s",
                str(e),
                exc_info=True
            )
            return Response(
                {
                    "status": "error",
                    "message": "Internal server error"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def get_tenant_signup_details(self, request):
        try:
            signup_id = request.query_params.get("id")

            if not signup_id:
                return Response(
                    {"message": "id query param is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            signup = TenantSignup.objects.get(id=signup_id)
            serializer = TenantSignupSerializer(signup)
            loginurl = settings.LOGIN_URL
            
            return Response({
                'status':'success',
                'message':'Get signup details successfully.',
                'data':serializer.data,
                'loginurl':loginurl
            })
        except Exception as e:
            logger.error('Error in signup details table data POST method: %s', str(e), exc_info=True)
            return Response({'status': ResStatus.error.value, 'message': 'Internal server error.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def tenant_signup(self, request):
        try:
            
            data = request.data
            email = data.get("email")
            phone = data.get("phone")
            company_name = data.get("company_name")
            subdomain = data.get("subdomain")

            # 🔹 Basic validation
            if not all([email, phone, company_name, subdomain]):
                return Response({
                    "status": "failed",
                    "message": "All fields are required"
                }, status=status.HTTP_400_BAD_REQUEST)

            email = email.lower().strip()
            subdomain = subdomain.lower().strip()

            # 🔹 Email already registered as user
            if User.objects.filter(email=email).exists():
                return Response({
                    "status": "failed",
                    "message": "Email already registered. Please login."
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Subdomain already used by tenant
            if Domain.objects.filter(domain=subdomain).exists():
                return Response({
                    "status": "failed",
                    "message": "Subdomain already in use"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Subdomain reserved by another signup
            existing_subdomain = TenantSignup.objects.filter(
                subdomain=subdomain
            ).exclude(email=email).exclude(status__in=["FAILED", "EXPIRED"])

            if existing_subdomain.exists():
                return Response({
                    "status": "failed",
                    "message": "Subdomain already reserved"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Signup must exist from OTP step
            signup = TenantSignup.objects.filter(email=email).first()

            if not signup:
                return Response({
                    "status": "failed",
                    "message": "OTP verification required first"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Require OTP verified
            if not signup.is_otp_verified:
                return Response({
                    "status": "failed",
                    "message": "Please verify OTP before continuing"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Update signup details
            with transaction.atomic():
                signup.phone = phone
                signup.company_name = company_name
                signup.subdomain = subdomain
                signup.status = "INACTIVE"   # becomes ACTIVE after payment
                signup.save(update_fields=[
                    "phone",
                    "company_name",
                    "subdomain",
                    "status",
                    "updated_at"
                ])

            return Response({
                "status": "success",
                "message": "Signup details saved successfully",
                "data": {
                    "signup_id": signup.id,
                    "email": signup.email,
                    "subdomain": signup.subdomain
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Tenant signup error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )    
              
    def create_payment_order(self, request):
        try:
            
            signup_id = request.data.get("signup_id")
            gateway_code = request.data.get("gateway")
            package_id = request.data.get("package_id")

            if not signup_id or not gateway_code:
                return Response({
                    "status": "failed",
                    "message": "signup_id and gateway are required"
                })

            try:
                signup = TenantSignup.objects.get(id=signup_id)
            except TenantSignup.DoesNotExist:
                return Response({
                    "status": "failed",
                    "message": "Invalid signup reference"
                })
                
            try:
                package = Package.objects.get(pckg_id=package_id)
            except TenantSignup.DoesNotExist:
                return Response({
                    "status": "failed",
                    "message": "Invalid package reference"
                })
                
            # 🔹 Get gateway instance (clean separation)
            try:
                gateway_instance, config = get_gateway_instance(gateway_code)
                
            except Exception:
                return Response({
                    "status": "failed",
                    "message": "Selected payment gateway is not available"
                })

            # 🔹 Create order (gateway-agnostic)
            gateway_response = gateway_instance.create_order(
                amount=package.pckg_price,
                currency=package.pckg_currency
            )

            with transaction.atomic():
                payment = TenantSignupPayment.objects.create(
                    signup=signup,
                    package = package,
                    amount = package.pckg_price,
                    currency = package.pckg_currency,
                    gateway=gateway_code,
                    gateway_order_id=gateway_response["order_id"],
                    status="CREATED",
                    raw_response=gateway_response["raw"]
                )

            return Response({
                "status": "success",
                "message": "Payment order created successfully",
                "data": {
                    "payment_id": payment.id,
                    "gateway": gateway_code,
                    "order_id": gateway_response["order_id"],
                    "amount": package.pckg_price,
                    "currency": package.pckg_currency,
                    "public_key": gateway_response.get("public_key"),
                    "payment_session_id": gateway_response.get("payment_session_id"),
                    "redirect_url": gateway_response.get("redirect_url")
                }
            })

        except Exception:
            logger.error("Create payment order error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def verify_payment(self, request):
        try:
           
            payment_id = int(request.data.get("payment_id"))
            gateway_code = request.data.get("gateway")
            gateway_payload = json.loads(request.data.get("gateway_payload"))
            
            
            # gateway_payload = request.data.get("gateway_payload")

            if not all([payment_id, gateway_code, gateway_payload]):
                return Response({
                    "status": "failed",
                    "message": "payment_id, gateway and gateway_payload are required"
                }, status=status.HTTP_400_BAD_REQUEST)

            try:
                payment = TenantSignupPayment.objects.select_related("signup").get(
                    id=payment_id,
                    gateway=gateway_code
                )
            except TenantSignupPayment.DoesNotExist:
                return Response({
                    "status": "failed",
                    "message": "Invalid payment reference"
                }, status=status.HTTP_400_BAD_REQUEST)

            # if payment.status == "SUCCESS":
            #     return Response({
            #         "status": "success",
            #         "message": "Payment already verified"
            #     })

            # 🔹 Get gateway instance
            try:
                gateway_instance, config = get_gateway_instance(gateway_code)
            except Exception:
                return Response({
                    "status": "failed",
                    "message": "Payment gateway not available"
                })

            # 🔹 Verify with gateway
            verification_result = gateway_instance.verify_payment(
                order_id=payment.gateway_order_id,
                payload=gateway_payload
            )

            if not verification_result["success"]:
                with transaction.atomic():
                    payment.status = "FAILED"
                    payment.raw_response = verification_result["raw"]
                    payment.save(update_fields=["status", "raw_response"])

                    payment.signup.status = "FAILED"
                    payment.signup.save(update_fields=["status"])
                    
                    transaction.on_commit(
                        lambda: self.notify_payment_failed(payment)
                    )

                return Response({
                    "status": "failed",
                    "message": "Payment verification failed"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Success flow
            with transaction.atomic():
                payment.status = "SUCCESS"
                payment.gateway_payment_id = verification_result.get("payment_id")
                payment.raw_response = verification_result["raw"]
                payment.save()

                payment.signup.status = "PAID"
                payment.signup.save(update_fields=["status"])
                
                def _dispatch_provision(pid=payment.id):
                    try:
                        provision_tenant_after_payment.delay(pid)
                        logger.info("Celery task queued: provision_tenant_after_payment | payment_id=%s", pid)
                    except Exception as broker_exc:
                        logger.critical(
                            "Broker unavailable — running provisioning synchronously | payment_id=%s | error=%s",
                            pid, broker_exc
                        )
                        try:
                            provision_tenant_after_payment(pid)
                        except Exception as sync_exc:
                            logger.exception(
                                "Synchronous provisioning also failed | payment_id=%s | error=%s",
                                pid, sync_exc
                            )

                transaction.on_commit(_dispatch_provision)
                
                # tenant = self._create_tenant_and_owner(payment.signup)
                # 🔥 Create tenant only once
                # tenant = payment.signup.tenant
                # if not tenant:
                #     tenant = self._create_tenant_and_owner(payment.signup)
                #     payment.signup.tenant = tenant
                #     payment.signup.save(update_fields=["tenant"])
                
                # subscription =self.create_subscription(
                #     tenant=tenant,
                #     package=payment.signup.package,
                #     payment=payment
                # )
                
                # # create notification
                # transaction.on_commit(
                #     lambda: self._notify_account_activated(tenant, subscription)
                # )

            return Response({
                "status": "success",
                "message": "Payment verified successfully",
                "data": {
                    "signup_id": payment.signup.id,
                    "payment_id": payment.id,
                    "gateway_payment_id": payment.gateway_payment_id
                }
            })

        except Exception:
            logger.error("Payment verification error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _notify_account_activated(self, tenant, subscription):
        
        NotificationService.send(
            notif_type=NotificationType.ACCESS_ENABLED,
            global_user=tenant.owner,
            context={
                "package": subscription.package.pckg_name,
                "end_date": subscription.end_date.date(),
                "tenant_name": tenant.name
            },
            extra_data={
                "tenant_id": tenant.id,
                "subscription_id": subscription.id
            }
        )
    
    def notify_payment_failed(self,payment):
        signup = payment.signup

        # You don't have a tenant yet → notify signup email user
        try:
            user = User.objects.get(email=signup.email)
        except User.DoesNotExist:
            user = None

        if not user:
            return

        already_sent = NotificationService.exists(
            notif_type=NotificationType.PAYMENT_FAILED,
            global_user=user,
            extra_data={"payment_id": payment.id}
        )
        if already_sent:
            return

        NotificationService.send(
            notif_type=NotificationType.PAYMENT_FAILED,
            global_user=user,
            context={
                "company_name": signup.company_name,
                "package_name": signup.package.pckg_name,
                "amount": payment.amount,
            },
            extra_data={
                "payment_id": payment.id,
                "signup_id": signup.id
            }
        )

        transaction.on_commit(
            lambda: send_payment_failed_email.delay(
                email=user.email,
                company_name=signup.company_name,
                package_name=signup.package.pckg_name,
                amount=str(payment.amount)
            )
        )
            
    @transaction.atomic
    def create_subscription(self, tenant, package, payment):
 
        # 🔒 LOCK tenant subscriptions (prevents race condition)
        active_sub = (
            TenantSubscription.objects
            .select_for_update()
            .filter(
                tenant=tenant,
                status="ACTIVE",
                end_date__gt=now()
            )
            .select_related("package")
            .first()
        )

        limits = package.limits.first()
        validity = limits.pcgl_validity_months or 1

        if not active_sub:
            start = now()
            status = "ACTIVE"

        else:
            if package.pckg_price > active_sub.package.pckg_price:
                # 🔼 upgrade
                active_sub.status = "EXPIRED"
                active_sub.save(update_fields=["status"])

                start = now()
                status = "ACTIVE"

            else:
                # 🔽 downgrade
                start = active_sub.end_date
                status = "SCHEDULED"

        end = start + relativedelta(months=validity)

        subscription = TenantSubscription.objects.create(
            tenant=tenant,
            package=package,
            payment=payment,
            start_date=start,
            end_date=end,
            status=status
        )

        self._create_snapshot(subscription)

        return subscription
    
    def _create_snapshot(self, subscription):
  
        limits = subscription.package.limits.first()
        if not limits:
            raise ValueError("Package limits not configured")

        TenantSubscriptionSnapshot.objects.create(
            subscription=subscription,
            package_name=subscription.package.pckg_name,
            price=subscription.package.pckg_price,
            currency=subscription.package.pckg_currency,
            max_events=limits.pcgl_max_events,
            max_storage_gb=limits.pcgl_max_storage_gb,
            max_photos=limits.pcgl_max_photos,
            max_users_per_event=limits.pcgl_max_users_per_event,
            max_admin_users = limits.pcgl_max_admin_users
        )
        
    def _generate_password(self, length=12):
        chars = string.ascii_letters + string.digits + "!@#$%"
        return "".join(secrets.choice(chars) for _ in range(length))
    
    @transaction.atomic
    def _create_tenant_and_owner(self, signup):
        password = self._generate_password()
        owner = User.objects.create_user(
            email=signup.email,
            phone=signup.phone,
            password=password,
            is_active=True,
            is_staff=True
        )

        schema_name = signup.subdomain.lower().replace("-", "_")

        # PUBLIC schema
        with schema_context("public"):
            tenant = Tenant.objects.create(
                name=signup.company_name,
                owner=owner,
                schema_name=schema_name
            )

            Domain.objects.create(
                domain=f"{signup.subdomain}.{settings.BASE_DOMAIN}",
                tenant=tenant,
                is_primary=True
            )

        tenant.add_user(owner, is_superuser=False)

        # TENANT schema
        with schema_context(schema_name):
            create_default_tenant_sidebar(owner)

        # 🚀 Send email ONLY after DB commit
        transaction.on_commit(lambda: EmailService.send_welcome_email(
            email=signup.email,
            password=password,
            subdomain=signup.subdomain
        ))

        return tenant
    
    def create_repurchase_order(self, request):
        tenant_id = request.data.get("tenant_id")
        package_id = request.data.get("package_id")
        gateway_code = request.data.get("gateway")

        if not all([tenant_id, package_id, gateway_code]):
            return Response({
                "status": "failed",
                "message": "tenant_id, package_id and gateway are required"
            }, status=400)

        tenant = Tenant.objects.filter(id=tenant_id).first()
        if not tenant:
            return Response({"status": "failed", "message": "Invalid tenant"}, status=400)

        package = Package.objects.filter(pckg_id=package_id, pckg_status="AC").first()
        if not package:
            return Response({"status": "failed", "message": "Invalid package"}, status=400)

        gateway_instance, config = get_gateway_instance(gateway_code)

        # 🔹 Create gateway order
        gateway_order = gateway_instance.create_order(
            amount=package.pckg_price,
            currency=package.pckg_currency
        )

        payment = TenantSignupPayment.objects.create(
            signup=None,  # ❗ No signup for repurchase
            gateway=gateway_code,
            gateway_order_id=gateway_order["order_id"],
            amount=package.pckg_price,
            currency=package.pckg_currency,
            status="CREATED",
            raw_response=gateway_order
        )

        return Response({
            "status": "success",
            "data": {
                "payment_id": payment.id,
                "order_id": gateway_order["order_id"],
                "amount": payment.amount,
                "currency": payment.currency,
                "public_key": config.pgty_api_key
            }
        })
    
    def verify_repurchase_payment(self, request):
        payment_id = request.data.get("payment_id")
        gateway_code = request.data.get("gateway")
        gateway_payload = request.data.get("gateway_payload")

        if not all([payment_id, gateway_code, gateway_payload]):
            return Response({
                "status": "failed",
                "message": "payment_id, gateway and gateway_payload are required"
            }, status=400)

        payment = TenantSignupPayment.objects.filter(
            id=payment_id,
            gateway=gateway_code
        ).first()

        if not payment:
            return Response({"status": "failed", "message": "Invalid payment"}, status=400)

        if payment.status == "SUCCESS":
            return Response({"status": "success", "message": "Already verified"})

        gateway_instance, _ = get_gateway_instance(gateway_code)

        verification = gateway_instance.verify_payment(
            order_id=payment.gateway_order_id,
            payload=gateway_payload
        )

        if not verification["success"]:
            payment.status = "FAILED"
            payment.raw_response = verification["raw"]
            payment.save(update_fields=["status", "raw_response"])

            return Response({
                "status": "failed",
                "message": "Payment verification failed"
            }, status=400)

        with transaction.atomic():
            payment.status = "SUCCESS"
            payment.gateway_payment_id = verification.get("payment_id")
            payment.raw_response = verification["raw"]
            payment.save()

            # 🔥 Create subscription
            subscription = self.create_subscription_for_repurchase(
                payment=payment
            )

        return Response({
            "status": "success",
            "message": "Subscription activated",
            "data": {
                "subscription_id": subscription.id
            }
        })
        
    def create_subscription_for_repurchase(self, payment):
        tenant = payment.tenant  # You should store tenant_id during order creation
        package = payment.package

        now = timezone.now()

        subscription = TenantSubscription.objects.create(
            tenant=tenant,
            package=package,
            payment=payment,
            start_date=now,
            end_date=now + relativedelta(months=package.limits.first().pcgl_validity_months),
            status="ACTIVE"
        )

        limits = package.limits.first()

        TenantSubscriptionSnapshot.objects.create(
            subscription=subscription,
            package_name=package.pckg_name,
            price=package.pckg_price,
            currency=package.pckg_currency,
            max_events=limits.pcgl_max_events,
            max_storage_gb=limits.pcgl_max_storage_gb,
            max_photos=limits.pcgl_max_photos,
            max_users_per_event=limits.pcgl_max_users_per_event
        )

        return subscription
    
    def payment_webhook(self, request):
        try:
            
            gateway_code = request.headers.get("X-PAYMENT-GATEWAY")

            if not gateway_code:
                return Response(
                    {"status": "failed", "message": "Gateway header missing"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 🔹 Load gateway
            try:
                gateway_instance, config = get_gateway_instance(gateway_code)
            except Exception:
                return Response(
                    {"status": "failed", "message": "Invalid gateway"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 🔹 Verify & parse webhook
            webhook_result = gateway_instance.handle_webhook(
                headers=request.headers,
                body=request.body
            )

            if not webhook_result["success"]:
                return Response(
                    {"status": "failed", "message": "Webhook verification failed"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            data = webhook_result["data"]

            payment_order_id = data["order_id"]
            payment_id = data.get("payment_id")
            payment_status = data["status"]  # SUCCESS / FAILED

            try:
                payment = TenantSignupPayment.objects.select_related("signup").get(
                    gateway_order_id=payment_order_id
                )
            except TenantSignupPayment.DoesNotExist:
                return Response({"status": "ignored"}, status=status.HTTP_200_OK)

            # 🔹 Idempotency
            if payment.status == "SUCCESS":
                return Response({"status": "already_processed"}, status=status.HTTP_200_OK)

            with transaction.atomic():
                if payment_status == "SUCCESS":
                    payment.status = "SUCCESS"
                    payment.gateway_payment_id = payment_id
                    payment.raw_response = data
                    payment.save()

                    payment.signup.status = "PAID"
                    payment.signup.save(update_fields=["status"])

                else:
                    payment.status = "FAILED"
                    payment.raw_response = data
                    payment.save()

                    payment.signup.status = "FAILED"
                    payment.signup.save(update_fields=["status"])

            return Response({"status": "processed"}, status=status.HTTP_200_OK)
            
            # Tanent creation
            
            
        except Exception:
            logger.error("Webhook processing error", exc_info=True)
            return Response(
                {"status": "error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def tenant_email_check(self, request):
        try:
            email = request.data.get('email')

            if not email:
                return Response(
                    {'status': 'error', 'message': 'Email is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            signup = TenantSignup.objects.filter(email__iexact=email).first()
            
            if signup:
                # Email exists
                return Response({
                    'status': 'success',
                    'message': 'Email found',
                    'data': {
                        'email_exists': True,
                        'is_paid': signup.status == 'ACTIVE',
                        'needs_otp': not signup.is_otp_verified,
                        'signup_id': signup.id
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'status': 'success',
                    'message': 'Email is new',
                    'data': {
                        'email_exists': False,
                        'is_paid': False,
                        'needs_otp': False
                    }
                }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in tenant_email_check: {str(e)}", exc_info=True)
            return Response(
                {'status': 'error', 'message': 'Error checking email'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def send_otp(self, request):
        try:
            email = request.data.get('email')
        
            if not email:
                return Response(
                    {'status': 'error', 'message': 'email required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            signup = TenantSignup.objects.filter(email__iexact=email).first()

            if signup:
                # Email exists - check resend cooldown
                if not signup.can_resend_otp():
                    return Response({
                        'status': 'error',
                        'message': 'Please wait 60 seconds before resending'
                    }, status=status.HTTP_429_TOO_MANY_REQUESTS)

                # Check max resends (3 per 24 hours)
                if signup.otp_resend_count >= 3:
                    last_reset = signup.otp_last_resend_at - timedelta(hours=24)
                    
                    if timezone.now() < last_reset + timedelta(hours=24):
                        return Response({
                            'status': 'error',
                            'message': 'Max resend attempts reached. Try again later'
                        }, status=status.HTTP_429_TOO_MANY_REQUESTS)
                    else:
                        signup.otp_resend_count = 0

                # Generate new OTP
                otp = self.utility.generate_otp()
                signup.otp_code = otp
                signup.otp_created_at = timezone.now()
                signup.otp_attempts = 0
                signup.otp_resend_count += 1
                signup.otp_last_resend_at = timezone.now()
                signup.save()

                # Send email
                from django.db import transaction
                
                transaction.on_commit(lambda: EmailService.send_tenant_otp_email(
                    email=signup.email,
                    otp=otp
                ))

                return Response({
                    'status': 'success',
                    'message': 'OTP sent to email',
                    'data': {
                        'email_sent': True,
                        'signup_id': signup.id,
                        'resend_count': signup.otp_resend_count
                    }
                }, status=status.HTTP_200_OK)
            else:
                
                otp = self.utility.generate_otp()
                
                signup = TenantSignup.objects.create(
                    email=email.lower(),
                    status='INITIATED',
                    otp_code=otp,
                    otp_created_at=timezone.now(),
                    otp_attempts=0,
                    otp_resend_count=1,
                    otp_last_resend_at=timezone.now()
                )

                # Send email
                from django.db import transaction
                transaction.on_commit(lambda: EmailService.send_tenant_otp_email(
                    email=signup.email,
                    otp=otp
                ))

                return Response({
                    'status': 'success',
                    'message': 'OTP sent to email',
                    'data': {
                        'signup_id': signup.id,
                        'email_sent': True,
                        'resend_count': 1
                    }
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"Error in tenant_send_otp: {str(e)}", exc_info=True)
            return Response(
                {'status': 'error', 'message': 'Error sending OTP'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def verify_otp(self, request):
        try:
            email = request.data.get('email')
            otp = request.data.get('otp')
            
            # Validate input
            if not email or not otp:
                return Response(
                    {'status': 'error', 'message': 'Email, subdomain, and OTP required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Find signup record
            signup = TenantSignup.objects.filter(email=email).first()
            
            if not signup:
                return Response({
                    'status': 'error',
                    'message': 'No signup found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Check if already verified
            # if signup.is_otp_verified:
            #     return Response({
            #         'status': 'error',
            #         'message': 'This account has already been verified'
            #     }, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if OTP expired
            if signup.is_otp_expired():
                signup.otp_attempts = 0
                signup.save(update_fields=['otp_attempts'])
                
                return Response({
                    'status': 'error',
                    'message': 'OTP expired. Please request a new one'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Check if OTP matches
            if int(signup.otp_code) != int(otp):
                signup.otp_attempts += 1
                signup.save(update_fields=['otp_attempts'])
                
                remaining_attempts = 5 - signup.otp_attempts
                
                # Block after 5 failed attempts
                if signup.otp_attempts >= 5:
                    return Response({
                        'status': 'error',
                        'message': 'Too many failed attempts. Please request a new OTP'
                    }, status=status.HTTP_429_TOO_MANY_REQUESTS)
                
                return Response({
                    'status': 'error',
                    'message': f'Invalid OTP. {remaining_attempts} attempts remaining'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            token_data = TenantJWTService.generate_tokens_for_signup(signup)
            
            if not token_data:
                return Response({
                    'status': 'error',
                    'message': 'Failed to generate authentication tokens'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Update signup record
            signup.is_otp_verified = True
            signup.otp_code = None  # Clear OTP
            signup.otp_attempts = 0
            signup.save()
            
            logger.info(f"OTP verified successfully for {signup.email}")
            
            return Response({
                'status': 'success',
                'message': 'OTP verified successfully',
                'data': {
                    'access': token_data['access'],
                    'refresh': token_data['refresh'],
                    'token_type': token_data['token_type'],
                    'expires_in': token_data['expires_in'],
                    'signup_id': token_data['signup_id'],
                    'email': token_data['email'],
                }
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Error verifying OTP: {str(e)}", exc_info=True)
            return Response(
                {'status': 'error', 'message': 'Error verifying OTP'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def get_tenent_subscriptions(self, request):
        try:
            signup_id = request.query_params.get("id")

            if not signup_id:
                return Response({
                    'status': 'failed',
                    'message': 'signup_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            subscriptions = TenantSubscription.objects.filter(
                signup_id=signup_id
            )

            serializer = TenantSubscriptionSerializer(subscriptions, many=True)

            return Response({
                'status': 'success',
                'message': 'Tenant subscriptions fetched successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error to get tenant subscriptions: {str(e)}", exc_info=True)
            return Response(
                {'status': 'error', 'message': 'Unable to get tenant subscriptions.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def update_tenant_signup_details(self, request):
        """
        Update tenant signup details (phone, company_name, subdomain)
        PUT /api/frontendpackages/update-tenant-signup/
        """
        try:
            
            signup_id = request.data.get("id")
            phone = request.data.get("phone")
            company_name = request.data.get("company_name")
            subdomain = request.data.get("subdomain")

            if not signup_id:
                return Response(
                    {"status": "failed", "message": "signup_id is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                signup = TenantSignup.objects.get(id=signup_id)
            except TenantSignup.DoesNotExist:
                return Response(
                    {"status": "failed", "message": "Signup not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # 🔹 Validate required fields
            if not all([phone, company_name, subdomain]):
                return Response(
                    {"status": "failed", "message": "phone, company_name, and subdomain are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Normalize subdomain
            subdomain = subdomain.lower().strip()

            # 🔹 Check if subdomain changed and is already in use
            if signup.subdomain != subdomain:
                if TenantSignup.objects.filter(
                    subdomain=subdomain
                ).exclude(id=signup_id).exists():
                    return Response({
                        "status": "failed",
                        "message": "Subdomain already in use"
                    }, status=status.HTTP_400_BAD_REQUEST)

                # Check if active domain exists
                if Domain.objects.filter(domain=subdomain).exists():
                    return Response({
                        "status": "failed",
                        "message": "Subdomain already reserved by active tenant"
                    }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Update fields
            signup.phone = phone
            signup.company_name = company_name
            signup.subdomain = subdomain
            signup.save(update_fields=['phone', 'company_name', 'subdomain'])

            serializer = TenantSignupSerializer(signup)
            
            return Response({
                "status": "success",
                "message": "Signup details updated successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error('Error in update signup details: %s', str(e), exc_info=True)
            return Response(
                {'status': 'error', 'message': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )        
     
class tanentsServices:
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
        
    def get_tenant_signup_details(self, request):
        """
        Get signup details for a specific tenant
        """
        try:
            
            tenant_id = request.query_params.get('id')
            
            if not tenant_id:
                return Response({
                    'status': 'error',
                    'message': 'Tenant ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            signup = TenantSignup.objects.filter(
                tenant_id=tenant_id
            ).first()
            
            if not signup:
                return Response({
                    'status': 'error',
                    'message': 'Signup details not found for this tenant'
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = TenantSignupSerializer(signup)
            
            return Response({
                'status': 'success',
                'message': 'Signup details retrieved successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error('Error fetching tenant signup details: %s', str(e), exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Failed to retrieve signup details',
                'dev':str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def admin_accounts_tabledata(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'id')
            ordering_dir = request.data.get('order[0][dir]', 'desc')
            
            search_domain_id = request.data.get('columns[0][search][value]')
            search_domain_name = request.data.get('columns[1][search][value]')
            search_startdate = request.data.get('columns[2][search][value]')
            search_enddate = request.data.get('columns[3][search][value]')
            
            queryset = Domain.objects.select_related('tenant').exclude(tenant__schema_name='public')
            
            
            if search_domain_id:
                queryset = queryset.filter(id=search_domain_id)
                
            if search_domain_name:
                queryset = queryset.filter(domain__icontains=search_domain_name)
            
            if search_startdate:
                queryset = queryset.filter(created_at__gte=search_startdate)
                
            if search_enddate:
                queryset = queryset.filter(created_at__lte=search_enddate)
            
            
            # ✅ Count of all records
            total_count = queryset.count()

            # ✅ Count of filtered records
            filtered_count = queryset.count()

            # ✅ Apply ordering (fixed direction logic)
            if ordering_dir == 'desc':
                queryset = queryset.order_by('-' + ordering_col)
            else:
                queryset = queryset.order_by(ordering_col)

            # Paginate the queryset
            queryset = queryset[start:start + length]

            serializer = DomainSerializer(queryset, many=True)

            return Response({
                'recordsFiltered': filtered_count,
                'recordsTotal': total_count,
                'draw': draw,
                'data': serializer.data
            })

        except Exception as e:
            logger.error('Error in mainadmin table data POST method: %s', str(e), exc_info=True)
            return Response(
                {
                    'status': ResStatus.error.value,
                    'message': 'Internal server error.',
                    'dev': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    def admin_tenant_subscriptions_tabledata(self, request):
        try:
            
            tenant_id = request.query_params.get('tenant')
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'id')
            ordering_dir = request.data.get('order[0][dir]', 'desc')
        
            queryset = TenantSubscription.objects.filter(tenant_id = tenant_id)
        
            # Count of all records
            total_count = TenantSubscription.objects.filter(tenant_id = tenant_id).count()

            # Count of filtered records
            filtered_count = queryset.count()

            # Apply ordering
            if ordering_dir == 'desc':
                queryset = queryset.order_by(ordering_col)
            else:
                queryset = queryset.order_by('-' + ordering_col)

            # Paginate the queryset
            queryset = queryset[start:start + length]

            serializer = TenantSubscriptionSerializer(queryset, many=True)

            return Response({
                'recordsFiltered': filtered_count,
                'recordsTotal': total_count,
                'draw': draw,
                'data': serializer.data
            })

        except Exception as e:
            logger.error('Error in mainadmin tanent subscription table data POST method: %s', str(e), exc_info=True)
            return Response({'status': ResStatus.error.value, 'message': 'Internal server error.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def client_admin_users_tabledata(self, request):
        return Response({
            "status": "success",
            "data": []  # replace with real data
        })


class paymentServices:
    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)      
        
    def create_cashfree_order(self, request):
        try:
            gateway_code = request.data.get("gateway")
            amount = request.data.get("amount")
            currency = request.data.get("currency")
            
            meta = {
                "customer_id":request.data.get("customer_id"),
                "customer_name":request.data.get("customer_name"),
                "customer_phone":request.data.get("customer_phone"),
                "customer_email":request.data.get("customer_email"),
            }

            # 🔹 Get gateway instance (clean separation)
            try:
                gateway_instance, config = get_gateway_instance(gateway_code)
                
            except Exception:
                return Response({
                    "status": "failed",
                    "message": "Selected payment gateway is not available"
                })

            # 🔹 Create order (gateway-agnostic)
            gateway_response = gateway_instance.create_order(
                amount=amount,
                currency=currency,
                meta =meta
            )

            return Response({
                "status": "success",
                "message": "Payment order created successfully",
                "data": {
                    "gateway": gateway_code,
                    "order_id": gateway_response["order_id"],
                    "public_key": gateway_response.get("public_key"),
                    "payment_session_id": gateway_response.get("payment_session_id"),
                    "redirect_url": gateway_response.get("redirect_url")
                }
            })

        except Exception:
            logger.error("Create payment order error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def verify_payment(self, request):
        try:
            gateway_order_id = request.data.get("gateway_order_id")
            gateway_code = request.data.get("gateway")
            
            if not all([gateway_order_id, gateway_code]):
                return Response({
                    "status": "failed",
                    "message": "gateway_order_id, gateway are required"
                }, status=status.HTTP_400_BAD_REQUEST)

            # 🔹 Get gateway instance
            try:
                gateway_instance, config = get_gateway_instance(gateway_code)
            except Exception:
                return Response({
                    "status": "failed",
                    "message": "Payment gateway not available"
                })

            # 🔹 Verify with gateway
            verification_result = gateway_instance.verify_payment(
                order_id=gateway_order_id
            )

            if not verification_result["success"]:
                return Response({
                    "status": "failed",
                    "message": "Payment verification failed"
                }, status=status.HTTP_400_BAD_REQUEST)

            return Response({
                "status": "success",
                "message": "Payment verified successfully",
                "data": {
                    "payment_id": verification_result['payment_id'],
                    "raw": verification_result['raw']
                }
            })

        except Exception:
            logger.error("Payment verification error", exc_info=True)
            return Response(
                {"status": "error", "message": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )            
