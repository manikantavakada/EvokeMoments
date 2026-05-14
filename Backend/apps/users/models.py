from tenant_users.tenants.models import UserProfile
from django.db import models
from django.utils import timezone

class User(UserProfile):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey('self',null=True,blank=True,on_delete=models.SET_NULL)
    
    created_at = models.DateTimeField(auto_now_add=True)
    """
    Global custom User model (stored in public schema).
    Inherits from django-tenant-users' UserProfile for full compatibility.
    Add custom fields here if needed (e.g., username, phone, etc.).
    """
    
    pass

    # Example extra fields you might add later:
    # username = models.CharField(max_length=150, unique=True, blank=True, null=True)
    # is_platform_admin = models.BooleanField(default=False)
    
class FCMToken(models.Model):
    """Firebase Cloud Messaging tokens"""
    
    DEVICE_TYPES = [
        ('web', 'Web Browser'),
        ('mobile', 'Mobile Browser'),
        ('app', 'Mobile App'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='fcm_tokens'
    )
    token = models.TextField(unique=True)
    device_type = models.CharField(max_length=50, choices=DEVICE_TYPES, default='web')
    device_name = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "FCM Token"
        verbose_name_plural = "FCM Tokens"
        ordering = ['-last_used']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['token']),
        ]
        unique_together = ('user', 'token')
    
    def __str__(self):
        return f"{self.user.email} ({self.device_type})"
    
    def mark_used(self):
        """Update last_used timestamp"""
        self.last_used = timezone.now()
        self.save(update_fields=['last_used'])
    
    def deactivate(self):
        """Deactivate this token"""
        self.is_active = False
        self.save(update_fields=['is_active'])