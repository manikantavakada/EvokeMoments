import logging
from celery import shared_task
from django.db import transaction
from django.utils.timezone import now
from apps.tenants.models import TenantSignupPayment, TenantSubscription
from apps.notifications.services import NotificationService
from apps.notifications.models import NotificationType
from apps.notifications.models import NotificationType, NotificationPriority
from apps.utility.utility import Utility
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django_tenants.utils import schema_context

from apps.tenants.provisioning import (
    create_tenant_and_owner,
    create_subscription
)

logger = logging.getLogger(__name__)
@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=120, retry_kwargs={"max_retries": 5})
def send_onboarding_email(self, email, tenant_name, plan_name, end_date):
    if not email:
        return

    context = {
        "tenant_name": tenant_name,
        "plan_name": plan_name,
        "end_date": end_date,
        "login_url": f"{settings.FRONTEND_URL}/login",
        "billing_url": f"{settings.FRONTEND_URL}/billing",
        "logo_url": getattr(settings, "EMAIL_LOGO_URL", ""),
    }

    html_message = render_to_string(
        "emails/tenant_onboarding_email_template.html",
        context
    )

    plain_message = strip_tags(html_message)

    message = EmailMultiAlternatives(
        subject=f"Your workspace {tenant_name} is ready",
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )

    message.attach_alternative(html_message, "text/html")
    message.send(fail_silently=False)

    logger.info("Onboarding email sent | email=%s", email)

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=120, retry_kwargs={"max_retries": 5})
def send_payment_failed_email(self, email, company_name, package_name, amount):
    if not email:
        return

    context = {
        "company_name": company_name,
        "package_name": package_name,
        "amount": amount,
        "retry_url": f"{settings.FRONTEND_URL}/billing",
        "logo_url": getattr(settings, "EMAIL_LOGO_URL", ""),
    }

    html_message = render_to_string(
        "emails/payment_failed.html",
        context
    )

    plain_message = strip_tags(html_message)

    message = EmailMultiAlternatives(
        subject="Payment failed — action required",
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )

    message.attach_alternative(html_message, "text/html")
    message.send(fail_silently=False)

    logger.info("Payment failed email sent | email=%s", email)

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=120, retry_kwargs={"max_retries": 5})
def send_payment_success_email(self, email, tenant_name, plan_name, amount, currency, payment_id, gateway):
    if not email:
        return

    context = {
        "tenant_name": tenant_name,
        "plan_name": plan_name,
        "amount": amount,
        "currency": currency,
        "payment_id": payment_id,
        "gateway": gateway,
        "billing_url": f"{settings.FRONTEND_URL}/billing",
        "logo_url": getattr(settings, "EMAIL_LOGO_URL", ""),
    }

    html_message = render_to_string(
        "emails/payment_success.html",
        context
    )
    plain_message = strip_tags(html_message)

    message = EmailMultiAlternatives(
        subject=f"Payment Success | {tenant_name}",
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )

    message.attach_alternative(html_message, "text/html")
    message.send(fail_silently=False)
    logger.info("Payment success email sent | email=%s | payment_id=%s", email, payment_id)

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=120, retry_kwargs={"max_retries": 5})
def send_subscription_expired_email(self, email, tenant_name, plan_name, expired_on):

    if not email:
        return

    context = {
        "email":email,
        "tenant_name": tenant_name,
        "plan_name": plan_name,
        "expired_on": expired_on,
        "billing_url": f"{settings.FRONTEND_URL}/billing",
        "logo_url": getattr(settings, "EMAIL_LOGO_URL", ""),
    }

    html_message = render_to_string(
        "emails/subscription_expired.html",
        context
    )

    plain_message = strip_tags(html_message)

    message = EmailMultiAlternatives(
        subject=f"Subscription expired for {tenant_name}",
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
    )

    message.attach_alternative(html_message, "text/html")
    message.send(fail_silently=False)

    logger.info("Subscription expired email sent | email=%s", email)

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def provision_tenant_after_payment(self, payment_id):
    """
    Async provisioning after payment success.
    Safe to retry.
    Idempotent.
    """
    try:
        
        payment = TenantSignupPayment.objects.select_related("signup").get(id=payment_id)
        signup = payment.signup

        # ✅ Prevent duplicate provisioning
        if TenantSubscription.objects.filter(payment=payment).exists():
            logger.info(f"Provisioning already completed for payment {payment_id}")
            return

        # 🔹 Create tenant if not exists
        tenant = signup.tenant
        is_new_tenant = False
        
        if not tenant:
            tenant = create_tenant_and_owner(signup)
            
            signup.tenant = tenant
            signup.save(update_fields=["tenant"])
            is_new_tenant = True

        # 🔹 Create subscription
        subscription = create_subscription(
            tenant=tenant,
            package=payment.package,
            payment=payment
        )

        admin_perms = Utility().get_tenant_admins(tenant)

        for admin_perm in admin_perms:
            
            # global_user = admin_perm.user

            already_sent = NotificationService.exists(
                notif_type=NotificationType.ACCESS_ENABLED,
                tenant=subscription.tenant,
                global_user=admin_perm,
                extra_data={"subscription_id": subscription.id}
            )
            if already_sent:
                continue

            NotificationService.send(
                notif_type=NotificationType.ACCESS_ENABLED,
                global_user=admin_perm,
                tenant=tenant,
                context={
                    "tenant_name": tenant.name,
                    "plan_name": subscription.package.pckg_name,
                    "end_date": subscription.end_date.date(),
                },
                extra_data={
                    "tenant_id": tenant.id,
                    "subscription_id": subscription.id
                }
            )
            
            email = admin_perm.email
            tenant_name = tenant.name
            plan_name = subscription.package.pckg_name
            amount = str(payment.amount)
            currency = payment.currency
            payment_id_val = payment.gateway_payment_id
            gateway_val = payment.gateway

            transaction.on_commit(
                
                lambda: send_payment_success_email.delay(
                    email=email,
                    tenant_name=tenant_name,
                    plan_name=plan_name,
                    amount=amount,
                    currency=currency,
                    payment_id=payment_id_val,
                    gateway=gateway_val
                )
                
            )
            
            # transaction.on_commit(
                
            #     lambda email=admin_perm.email: (
            #         send_onboarding_email.delay(
            #             email=email,
            #             tenant_name=tenant.name,
            #             plan_name=subscription.package.pckg_name,
            #             end_date=str(subscription.end_date.date())
            #         )if is_new_tenant else None,
            #         send_payment_success_email.delay(
            #             email=email,
            #             tenant_name=tenant.name,
            #             plan_name=subscription.package.pckg_name,
            #             amount=str(payment.amount),
            #             currency=payment.currency,
            #             payment_id=payment.gateway_payment_id,
            #             gateway=payment.gateway
            #         )
            #     )
            # )
            
            signup.status = "ACTIVE"
            signup.save(update_fields=["status"])

        logger.info(f"Tenant provisioned successfully for payment {payment_id}")

    except Exception:
        logger.exception("Tenant provisioning failed")
        raise

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=60, retry_kwargs={"max_retries": 3})
def notify_subscription_expiry(self, subscription_id):
    """
    Send in-app + email notifications to tenant admins for subscriptions
    expiring in 3 days. Handles tenant schema switching automatically.
    """
    subscription = TenantSubscription.objects.select_related(
        "tenant", "package"
    ).get(id=subscription_id, status="ACTIVE")

    tenant = subscription.tenant

    # ⚡ Switch to tenant schema
    with schema_context(tenant.schema_name):
        # Get tenant admins
        admins = Utility().get_tenant_admins(tenant)

        for global_user in admins:
            
            # global_user = admin_perm.profile

            already_sent = NotificationService.exists(
                notif_type=NotificationType.SUBSCRIPTION_EXPIRY_WARNING,
                global_user=global_user,
                extra_data={"subscription_id": subscription.id},
                tenant=tenant
            )

            if not already_sent:
                NotificationService.send(
                    notif_type=NotificationType.SUBSCRIPTION_EXPIRY_WARNING,
                    global_user=global_user,
                    tenant=tenant,
                    context={
                        "tenant_name": tenant.name,
                        "plan_name": subscription.package.pckg_name,
                        "end_date": subscription.end_date.date(),
                        "days_left": 3
                    },
                    extra_data={
                        "tenant_id": tenant.id,
                        "subscription_id": subscription.id
                    }
                )

            # 📧 Queue email after DB commit
            transaction.on_commit(
                lambda email=global_user.email: send_subscription_expired_email.delay(
                    email=email,
                    tenant_name=tenant.name,
                    plan_name=subscription.package.pckg_name,
                    expired_on=str(subscription.end_date.date())
                )
            )
             
@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=60, retry_kwargs={"max_retries": 3})
def check_storage_limit(self, subscription_id):
    try:
        with transaction.atomic():
            sub = TenantSubscription.objects.select_related("tenant").get(
                id=subscription_id,
                status="ACTIVE"
            )

            snapshot = sub.snapshot
            if not snapshot.max_storage_gb:
                return  # unlimited plan

            tenant = sub.tenant

            used_bytes = Utility.get_tenant_storage_bytes(tenant)
            used_gb = Utility.bytes_to_gb(used_bytes)
            limit_gb = float(snapshot.max_storage_gb)

            if used_gb < limit_gb:
                return

            # prevent duplicate alerts
            already_sent = NotificationService.exists(
                notif_type=NotificationType.STORAGE_LIMIT_REACHED,
                subscription_id=sub.id
            )
            if already_sent:
                return
            
            admin_perms = Utility.get_tenant_admins(tenant)

            for admin_perm in admin_perms:
                global_user = admin_perm.user

                NotificationService.send(
                    notif_type=NotificationType.STORAGE_LIMIT_REACHED,
                    global_user=global_user,
                    priority=NotificationPriority.CRITICAL,
                    context={
                        "tenant_name": tenant.name,
                        "used_gb": round(used_gb, 2),
                        "limit_gb": limit_gb,
                    },
                    extra_data={
                        "tenant_id": tenant.id,
                        "subscription_id": sub.id,
                        "storage_used_gb": used_gb,
                        "storage_limit_gb": limit_gb,
                    }
                )
                
            # OPTIONAL: block uploads flag
            # tenant.is_storage_blocked = True
            # tenant.save(update_fields=["is_storage_blocked"])

    except TenantSubscription.DoesNotExist:
        pass

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=60, retry_kwargs={"max_retries": 3})
def process_subscription_expired(self, subscription_id):
    try:
        with transaction.atomic():

            subscription = TenantSubscription.objects.select_related(
                "tenant", "plan"
            ).get(id=subscription_id)

            # ✅ idempotency check
            if subscription.status == "EXPIRED":
                logger.info("Subscription already expired | id=%s", subscription_id)
                return

            # ✅ mark expired
            subscription.status = "EXPIRED"
            subscription.save(update_fields=["status"])

            tenant = subscription.tenant

            # ✅ soft lock tenant (recommended SaaS practice)
            tenant.is_active = False
            tenant.save(update_fields=["is_active"])
          
            # ✅ fetch tenant admins
            admin_users = Utility.get_tenant_admins(tenant)

            for tenant_user in admin_users:
                global_user = tenant_user.user

                # prevent duplicate notifications
                already_sent = NotificationService.exists(
                    notif_type=NotificationType.SUBSCRIPTION_EXPIRED,
                    global_user=global_user,
                    extra_data={"subscription_id": subscription.id}
                )

                if already_sent:
                    continue

                # 🔔 create in-app notification
                NotificationService.send(
                    notif_type=NotificationType.SUBSCRIPTION_EXPIRED,
                    global_user=global_user,
                    tenant=tenant,
                    context={
                        "tenant_name": tenant.name,
                        "plan_name": subscription.plan.name,
                        "expired_on": subscription.end_date.date(),
                    },
                    extra_data={
                        "subscription_id": subscription.id,
                        "tenant_id": tenant.id
                    }
                )

                # 📧 queue email AFTER DB commit
                transaction.on_commit(
                    lambda email=global_user.email: send_subscription_expired_email.delay(
                        email=email,
                        tenant_name=tenant.name,
                        plan_name=subscription.plan.name,
                        expired_on=str(subscription.end_date.date())
                    )
                )

            logger.info(
                "Subscription expired processed | sub_id=%s | tenant=%s",
                subscription.id,
                tenant.name
            )

    except TenantSubscription.DoesNotExist:
        logger.warning("Subscription not found | id=%s", subscription_id)