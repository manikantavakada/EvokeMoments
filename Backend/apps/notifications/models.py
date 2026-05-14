from django.db import models
from django.contrib.auth.models import User
from apps.events.models import EventUser, Events
from apps.users.models import User

class NotificationType(models.TextChoices):
    """Notification type classification"""
    BUDGET_ALERT = 'budget_alert', 'Budget Alert'
    BUDGET_WARNING = 'budget_warning', 'Budget Warning'
    BUDGET_EXCEEDED = 'budget_exceeded', 'Budget Exceeded'
    
    EVENT_CREATED = 'event_created', 'Event Created'
    EVENT_UPDATED = 'event_updated', 'Event Updated'
    EVENT_DELETED = 'event_deleted', 'Event Deleted'
    
    PHOTO_UPLOAD = 'photo_upload', 'Photo Upload'
    PHOTO_UPLOAD_COMPLETE = 'photo_upload_complete', 'Photo Upload Complete'
    PHOTO_UPLOADED = 'photo_uploaded', 'Photo Uploaded'
    
    INDEXING_STARTED = 'indexing_started', 'Indexing Started'
    INDEXING_COMPLETE = 'indexing_complete', 'Indexing Complete'
    INDEXING_FAILED = 'indexing_failed', 'Indexing Failed'
    
    ACCESS_ENABLED = 'access_enabled', 'Access Enabled'
    ACCESS_DISABLED = 'access_disabled', 'Access Disabled'
    
    USER_REGISTERED = 'user_registered', 'User Registered'
    USER_ACCESS_GRANTED = 'user_access_granted', 'User Access Granted'
    USER_ACCESS_DENIED = 'user_access_denied', 'User Access Denied'
    
    ANALYSIS_COMPLETE = 'analysis_complete', 'Analysis Complete'
    FACE_RECOGNITION = 'face_recognition', 'Face Recognition'
    
    DOWNLOAD_ACTIVITY = 'download_activity', 'Download Activity'
    DAILY_SUMMARY = 'daily_summary', 'Daily Summary'
    WEEKLY_SUMMARY = 'weekly_summary', 'Weekly Summary'
    
    SYSTEM_ALERT = 'system_alert', 'System Alert'
    STORAGE_LIMIT_REACHED = "STORAGE_LIMIT_REACHED", "Storage Limit Reached"
    
    SUBSCRIPTION_EXPIRED = "SUBSCRIPTION_EXPIRED", "Subscription expired"
    
    PAYMENT_SUCCESS = "PAYMENT_SUCCESS" , "Payment success"
    
    SUBSCRIPTION_EXPIRY_WARNING = 'SUBSCRIPTION_EXPIRY_WARNING', "Subscription expiry warning"

class NotificationPriority(models.TextChoices):
    """Notification priority levels"""
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    CRITICAL = 'critical', 'Critical'

class NotificationStatus(models.TextChoices):
    """Notification delivery status"""
    PENDING = 'pending', 'Pending'
    SENT = 'sent', 'Sent'
    READ = 'read', 'Read'
    ARCHIVED = 'archived', 'Archived'

class Notification(models.Model):
    """
    Main notification model
    Stores notifications for both EventUsers and GlobalUsers
    """
    notif_id = models.BigAutoField(primary_key=True)
    
    # Recipient (can be EventUser or GlobalUser)
    notif_event_user = models.ForeignKey(
        EventUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications_as_event_user',
        db_index=True
    )
    
    notif_global_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications_as_global_user',
        db_index=True
    )
    
    # Notification content
    notif_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices,
        db_index=True
    )
    notif_title = models.CharField(max_length=255)
    notif_message = models.TextField()
    notif_description = models.TextField(blank=True, null=True)
    
    # Related objects
    notif_event = models.ForeignKey(
        Events,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
        db_index=True
    )
    
    # Priority and status
    notif_priority = models.CharField(
        max_length=20,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM,
        db_index=True
    )
    
    notif_status = models.CharField(
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING,
        db_index=True
    )
    
    # Additional data (JSON for flexibility)
    notif_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional context data (e.g., {'storage_used': '50GB', 'storage_limit': '100GB'})"
    )
    
    # Action URL
    notif_action_url = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        help_text="URL to navigate when notification is clicked"
    )
    
    # Timestamps
    notif_created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    notif_read_at = models.DateTimeField(null=True, blank=True)
    notif_sent_at = models.DateTimeField(null=True, blank=True)
    notif_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Auto-archive after this date"
    )
    
    class Meta:
        db_table = 'notifications'
        indexes = [
            models.Index(fields=['notif_event_user', 'notif_status', '-notif_created_at']),
            models.Index(fields=['notif_global_user', 'notif_status', '-notif_created_at']),
            models.Index(fields=['notif_type', '-notif_created_at']),
            models.Index(fields=['notif_priority', 'notif_status']),
        ]
        ordering = ['-notif_created_at']
    
    def mark_as_read(self):
        """Mark notification as read"""
        from django.utils import timezone
        if self.notif_status != NotificationStatus.READ:
            self.notif_status = NotificationStatus.READ
            self.notif_read_at = timezone.now()
            self.save(update_fields=['notif_status', 'notif_read_at'])
    
    def mark_as_unread(self):
        """Mark notification as read"""
        from django.utils import timezone
        if self.notif_status != NotificationStatus.PENDING:
            self.notif_status = NotificationStatus.PENDING
            self.notif_read_at = timezone.now()
            self.save(update_fields=['notif_status', 'notif_read_at'])
    
    
    def mark_as_archived(self):
        """Archive notification"""
        if self.notif_status != NotificationStatus.ARCHIVED:
            self.notif_status = NotificationStatus.ARCHIVED
            self.save(update_fields=['notif_status'])
    
    def __str__(self):
        recipient = self.notif_event_user or self.notif_global_user
        return f"{self.notif_type} - {recipient}"

class BudgetNotification(models.Model):
    """
    Specialized model for budget alerts
    Tracks storage usage and quota violations
    """
    bdgt_notif_id = models.BigAutoField(primary_key=True)
    
    notif = models.OneToOneField(
        Notification,
        on_delete=models.CASCADE,
        related_name='budget_notification'
    )
    
    # Budget details
    bdgt_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='budget_notifications',
        db_index=True
    )
    
    bdgt_storage_used_bytes = models.BigIntegerField()
    bdgt_storage_limit_bytes = models.BigIntegerField()
    bdgt_usage_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Storage usage as percentage (0-100)"
    )
    
    # Threshold that triggered this notification
    bdgt_threshold_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Threshold percentage that triggered alert (e.g., 75, 90, 100)"
    )
    
    bdgt_created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = 'budget_notifications'
        indexes = [
            models.Index(fields=['bdgt_user', '-bdgt_created_at']),
            models.Index(fields=['bdgt_threshold_percentage']),
        ]
    
    def __str__(self):
        return f"Budget Alert {self.bdgt_usage_percentage}% - {self.bdgt_user}"

class NotificationPreference(models.Model):
    """
    User notification preferences
    Controls which notifications each user receives
    """
    notif_pref_id = models.BigAutoField(primary_key=True)
    
    # User
    notif_pref_event_user = models.OneToOneField(
        EventUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notification_preference'
    )
    
    notif_pref_global_user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notification_preference'
    )
    
    # Preferences
    notif_pref_email_enabled = models.BooleanField(default=True)
    notif_pref_in_app_enabled = models.BooleanField(default=True)
    notif_pref_budget_alerts = models.BooleanField(default=True)
    notif_pref_event_updates = models.BooleanField(default=True)
    notif_pref_download_summary = models.BooleanField(default=True)
    notif_pref_system_alerts = models.BooleanField(default=False)
    
    # Quiet hours (don't send notifications during these hours)
    notif_pref_quiet_hours_start = models.TimeField(
        null=True,
        blank=True,
        help_text="Start quiet hours (e.g., 22:00)"
    )
    notif_pref_quiet_hours_end = models.TimeField(
        null=True,
        blank=True,
        help_text="End quiet hours (e.g., 08:00)"
    )
    
    notif_pref_created_at = models.DateTimeField(auto_now_add=True)
    notif_pref_updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notification_preferences'
    
    def __str__(self):
        user = self.notif_pref_event_user or self.notif_pref_global_user
        return f"Preferences - {user}"

class NotificationTemplate(models.Model):
    """
    Reusable notification templates
    Standardizes notification messages
    """
    tmpl_id = models.BigAutoField(primary_key=True)
    
    tmpl_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices,
        unique=True
    )
    
    tmpl_title = models.CharField(max_length=255)
    tmpl_message = models.TextField(
        help_text="Use {variable} for dynamic content"
    )
    tmpl_description = models.TextField(
        blank=True,
        null=True,
        help_text="Use {variable} for dynamic content"
    )
    
    tmpl_default_priority = models.CharField(
        max_length=20,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM
    )
    
    tmpl_is_active = models.BooleanField(default=True)
    tmpl_created_at = models.DateTimeField(auto_now_add=True)
    tmpl_updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notification_templates'
    
    def __str__(self):
        return f"{self.tmpl_type} - {self.tmpl_title}"
    
    def render(self, context):
        """Render template with context variables"""
        return {
            'title': self.tmpl_title.format(**context),
            'message': self.tmpl_message.format(**context),
            'description': self.tmpl_description.format(**context) if self.tmpl_description else '',
        }
