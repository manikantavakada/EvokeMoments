import secrets
import string
from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils.timezone import now
from django.conf import settings
from apps.utility.emailservice import EmailService
from django_tenants.utils import schema_context
from apps.tenantsidemenu.models import *
from django.contrib.auth import get_user_model
User = get_user_model()
from apps.tenants.models import (
    Tenant,
    Domain,
    TenantSubscription,
    TenantSubscriptionSnapshot
)
from public.constants import DEFAULT_TANENT_MENU

def _generate_password(length=12):
    chars = string.ascii_letters + string.digits + "!@#$%"
    return "".join(secrets.choice(chars) for _ in range(length))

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

@transaction.atomic
def create_tenant_and_owner(signup):
    password = _generate_password()
    
    owner = User.objects.create_user(
            email=signup.email,
            phone=signup.phone,
            password=password,
            is_active=True,
            is_staff=True
        )

    schema_name = signup.subdomain.lower().replace("-", "_")

    with schema_context("public"):
    
        tenant = Tenant.objects.create(
            name=signup.company_name,
            owner=owner,
            schema_name=schema_name
        )

        Domain.objects.create(
            domain=f"{signup.subdomain}.evomomentsframe.in",
            tenant=tenant,
            is_primary=True
        )
        
    # tenant.add_user(owner, is_superuser=False)
    if not tenant.user_set.filter(pk=owner.pk).exists():
        tenant.add_user(owner, is_superuser=False)    

    # tenant.add_user(owner, is_superuser=False)

    with schema_context(schema_name):
        create_default_tenant_sidebar(owner)

    transaction.on_commit(lambda: EmailService.send_welcome_email(
        email=signup.email,
        password=password,
        subdomain=signup.subdomain
    ))

    return tenant

@transaction.atomic
def create_subscription(tenant, package, payment):
    active_sub = (
        TenantSubscription.objects
        .select_for_update()
        .filter(tenant=tenant, status="ACTIVE", end_date__gt=now())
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
            active_sub.status = "EXPIRED"
            active_sub.save(update_fields=["status"])
            start = now()
            status = "ACTIVE"
        else:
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

    _create_snapshot(subscription)
    return subscription

def _create_snapshot(subscription):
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
        max_admin_users=limits.pcgl_max_admin_users
    )
