from django.db import models
from django_tenants.models import DomainMixin
from tenant_users.tenants.models import TenantBase, UserProfile
from apps.utility.models import TimeStampedModel
from apps.users.models import User
from django.utils import timezone
from datetime import timedelta

class Tenant(TenantBase, TimeStampedModel):
    name = models.CharField(max_length=100)
    logo = models.ImageField(
        upload_to="tenant_logos/",
        null=True,
        blank=True
    )
    
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Controls tenant access to the platform"
    )
    

class Domain(DomainMixin, TimeStampedModel):
    pass

class Package(TimeStampedModel):
    """
    PUBLIC SCHEMA
    Master package table (Silver, Gold, etc.)
    """

    STATUS_CHOICES = (
        ("AC", "Active"),
        ("NA", "Inactive"),
        ("DL", "Deprecated"),
    )
    pckg_id = models.AutoField(primary_key=True)
    pckg_name = models.CharField(max_length=100, unique=True)
    pckg_description = models.TextField(blank=True)
    pckg_price = models.DecimalField(max_digits=10, decimal_places=2)
    pckg_currency = models.CharField(max_length=5, default="USD")
    pckg_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="AC", db_index=True)
    
    pckg_created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_packages"
    )

    # 🔍 Audit
    pckg_last_updated_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="updated_packages"
    )
    
    pckg_adate = models.DateTimeField(auto_now_add=True)
    pckg_ludate = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "packages"
        verbose_name = "Package"
        verbose_name_plural = "Packages"

    def __str__(self):
        return self.package_name

class Feature(models.Model):
    """
    PUBLIC SCHEMA
    Master list of available features (capabilities)
    Example: Custom Domain, Remove Branding, AI Album
    """

    STATUS_CHOICES = (
        ("AC", "Active"),
        ("NA", "Inactive"),
    )

    fetr_id = models.AutoField(primary_key=True)
    fetr_code = models.CharField(max_length=50, unique=True)
    fetr_name = models.CharField(max_length=100)
    fetr_description = models.TextField(blank=True)

    fetr_status = models.CharField(
        max_length=2,
        choices=STATUS_CHOICES,
        default="AC"
    )

    fetr_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "features"
        
class PackageFeature(models.Model):
    """
    PUBLIC SCHEMA
    Master list of available features (capabilities)
    Example: Custom Domain, Remove Branding, AI Album
    """

    STATUS_CHOICES = (
        ("AC", "Active"),
        ("NA", "Inactive"),
    )

    pcft_id = models.AutoField(primary_key=True)
    pcft_pckg_id = models.ForeignKey(Package, on_delete=models.CASCADE, null=True, blank=True)
    pcft_fetr_id = models.ForeignKey(Feature, on_delete=models.CASCADE, null=True, blank=True)
    pcft_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "package_features"
        
class PackageLimit(TimeStampedModel):
    """
    PUBLIC SCHEMA
    One-to-one limits per package.
    NULL = unlimited
    """
    pcgl_id = models.AutoField(primary_key=True)
    pcgl_pckg_id = models.ForeignKey(Package, on_delete=models.CASCADE, related_name="limits")
    pcgl_max_events = models.PositiveIntegerField(null=True, blank=True, help_text="NULL = unlimited events")
    pcgl_validity_months = models.PositiveIntegerField(null=True, blank=True, help_text="NULL = unlimited validity")
    pcgl_max_storage_gb = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="NULL = unlimited storage")
    pcgl_max_photos = models.BigIntegerField(null=True, blank=True, help_text="NULL = unlimited photos")
    pcgl_max_users_per_event = models.PositiveIntegerField(null=True, blank=True, help_text="NULL = unlimited users per event")
    pcgl_max_admin_users = models.PositiveIntegerField(default=0, null=True, blank=True, help_text="NULL = unlimited admin users per tanent")
    pcgl_require_mobile_verification = models.BooleanField(default=True)
    
    class Meta:
        db_table = "package_limits"
        verbose_name = "Package Limit"
        verbose_name_plural = "Package Limits"

class TenantSignup(models.Model):
    """
    PUBLIC SCHEMA
    Represents an intent to create a tenant AFTER successful payment.
    """

    email = models.EmailField()
    phone = models.CharField(max_length=20)
    company_name = models.CharField(max_length=150)

    subdomain = models.CharField(max_length=50, unique=True, null=True,
        blank=True)

    STATUS_CHOICES = (
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="INACTIVE"
    )

    tenant = models.OneToOneField(
        "tenants.Tenant",
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    
    otp_code = models.CharField(max_length=6, null=True, blank=True)  # 6-digit OTP
    otp_created_at = models.DateTimeField(null=True, blank=True)
    otp_attempts = models.IntegerField(default=0)  
    otp_resend_count = models.IntegerField(default=0) 
    otp_last_resend_at = models.DateTimeField(null=True, blank=True)
    is_otp_verified = models.BooleanField(default=False)

    class Meta:
        db_table = "tenant_signups"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["subdomain"]),
            models.Index(fields=["status"]),
        ]
        
    def is_otp_expired(self):
        """Check if OTP is expired (10 minutes)"""
        if not self.otp_created_at:
            return True
        return timezone.now() > self.otp_created_at + timedelta(minutes=10)

    def can_resend_otp(self):
        """Check if can resend (60 second cooldown)"""
        if not self.otp_last_resend_at:
            return True
        return timezone.now() > self.otp_last_resend_at + timedelta(seconds=60)


    def __str__(self):
        return f"{self.id} ({self.email})"

class OTPRequest(models.Model):

    OTP_TYPE = (
        ("SIGNUP", "Signup Verification"),
        ("LOGIN", "Login Verification"),
        ("PASSWORD_RESET", "Password Reset"),
    )

    CHANNEL = (
        ("EMAIL", "Email"),
        ("SMS", "SMS"),
    )

    STATUS = (
        ("SENT", "Sent"),
        ("VERIFIED", "Verified"),
        ("EXPIRED", "Expired"),
        ("FAILED", "Failed"),
    )

    otp_id = models.AutoField(primary_key=True)
    signup = models.ForeignKey(
        TenantSignup,
        on_delete=models.CASCADE,
        related_name="otp_requests",
        null=True,
        blank=True
    )
    otp_type = models.CharField(max_length=20, choices=OTP_TYPE)
    channel = models.CharField(max_length=10, choices=CHANNEL)
    destination = models.CharField(max_length=150)
    otp_code = models.CharField(max_length=6)
    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default="SENT"
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = "otp_requests"
        indexes = [
            models.Index(fields=["destination"]),
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
        ]

    def is_expired(self):
        return timezone.now() > self.expires_at

    def can_attempt(self):
        return self.attempts < self.max_attempts and not self.is_expired()

class TenantSignupPayment(models.Model):
    """
    PUBLIC SCHEMA
    Tracks each payment attempt via any gateway.
    """
    
    signup = models.ForeignKey(
        TenantSignup,
        on_delete=models.CASCADE,
        related_name="payments",
        null=True,
        blank=True
    )
    
    package = models.ForeignKey(
        Package,
        on_delete=models.PROTECT,
        related_name="payments",
        null=True,
        blank=True
    )

    PAYMENT_GATEWAY = (
        ("RAZORPAY", "Razorpay"),
        ("PHONEPE", "PhonePe"),
        ("CASHFREE", "Cashfree"),
        ("STRIPE", "Stripe"),
    )
    
    gateway = models.CharField(max_length=20, choices=PAYMENT_GATEWAY)
    gateway_order_id = models.CharField(max_length=100, db_index=True)
    gateway_payment_id = models.CharField(max_length=100, null=True, blank=True)
    gateway_signature = models.CharField(max_length=255, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default="INR")

    PAYMENT_STATUS = (
        ("CREATED", "Created"),
        ("SUCCESS", "Success"),
        ("FAILED", "Failed"),
        ("REFUNDED", "Refunded"),
    )
    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default="CREATED"
    )

    raw_response = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tenant_signup_payments"
        indexes = [
            models.Index(fields=["gateway", "gateway_order_id"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.gateway} - {self.gateway_order_id}"

class BankAccount(models.Model):
    """
    PUBLIC SCHEMA
    Used for settlements / payouts
    """

    PURPOSE_CHOICES = (
        ("COLLECTION", "Collection"),
        ("PAYOUT", "Payout"),
    )

    ACCOUNT_TYPE = (
        ("SB", "Savings"),
        ("CD", "Current"),
    )

    COUNTRY_TYPE = (
        ("IND", "India"),
        ("FRN", "Foreign"),
    )

    STATUS = (
        ("AC", "Active"),
        ("NA", "Inactive"),
        ("DL", "Deleted"),
    )
    baac_id = models.AutoField(primary_key=True)
    baac_purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES)
    baac_number = models.CharField(max_length=30)
    baac_account_name = models.CharField(max_length=120)
    baac_account_type = models.CharField(max_length=2, choices=ACCOUNT_TYPE)

    baac_bank_name = models.CharField(max_length=80)
    baac_branch = models.CharField(max_length=80)
    baac_ifsc_code = models.CharField(max_length=11)

    baac_upi_id = models.CharField(max_length=50, null=True, blank=True)
    baac_upi_qrcode = models.CharField(max_length=255, null=True, blank=True)

    baac_country_type = models.CharField(max_length=3, choices=COUNTRY_TYPE, default="IND")
    baac_status = models.CharField(max_length=2, choices=STATUS, default="AC")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bank_accounts"

class PaymentGateway(models.Model):
    pygw_id = models.AutoField(primary_key=True)
    pygw_code = models.CharField(max_length=10, unique=True)  # RAZORPAY, PHONEPE
    pygw_name = models.CharField(max_length=50)

    class Meta:
        db_table = "payment_gateways"

class PaymentGatewayConfig(models.Model):
    MODE = (
        ("TEST", "Test"),
        ("LIVE", "Live"),
    )

    STATUS = (
        ("AC", "Active"),
        ("NA", "Inactive"),
    )
    
    pgty_id = models.AutoField(primary_key=True)
    pgty_gateway = models.ForeignKey(PaymentGateway, on_delete=models.CASCADE)

    pgty_mode = models.CharField(max_length=10, choices=MODE)
    pgty_status = models.CharField(max_length=2, choices=STATUS, default="NA")

    pgty_api_key = models.CharField(max_length=255)
    pgty_api_secret = models.CharField(max_length=255)
    pgty_salt_key = models.CharField(max_length=255, null=True, blank=True)

    pgty_webhook_secret = models.CharField(max_length=255, null=True, blank=True)

    pgty_bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    pgty_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payment_gateway_configs"
        unique_together = ("pgty_gateway", "pgty_mode")

class TenantSubscription(models.Model):
    STATUS_CHOICES = (
        ("ACTIVE", "Active"),
        ("SCHEDULED", "Scheduled"),
        ("EXPIRED", "Expired"),
        ("CANCELLED", "Cancelled"),
    )
    
    signup = models.ForeignKey(
        TenantSignup,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="subscriptions"
    )

    package = models.ForeignKey(
        Package,
        on_delete=models.PROTECT
    )

    payment = models.ForeignKey(
        TenantSignupPayment,
        on_delete=models.PROTECT
    )

    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tenant_subscriptions"
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["end_date"]),
        ]
           
class TenantSubscriptionSnapshot(models.Model):
    subscription = models.OneToOneField(
        TenantSubscription,
        on_delete=models.CASCADE,
        related_name="snapshot"
    )

    package_name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=5)

    max_events = models.PositiveIntegerField(null=True, blank=True)
    max_storage_gb = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_photos = models.BigIntegerField(null=True, blank=True)
    max_users_per_event = models.PositiveIntegerField(null=True, blank=True)
    max_admin_users = models.PositiveIntegerField(null=True, blank=True, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tenant_subscription_snapshots"