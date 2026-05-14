from rest_framework import serializers
from apps.events.models import EventUser
from apps.users.models import User
from .models import (
    Notification,
    BudgetNotification,
    NotificationPreference,
    NotificationType,
    NotificationPriority,
    NotificationStatus
)


class NotificationListSerializer(serializers.ModelSerializer):
    """Minimal notification serializer for list views"""
    recipient = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = [
            'notif_id',
            'notif_type',
            'notif_title',
            'notif_message',
            'notif_priority',
            'notif_status',
            'notif_action_url',
            'notif_created_at',
            'notif_read_at',
            'recipient'
        ]
    
    def get_recipient(self, obj):
        """Get recipient name"""
        if obj.notif_event_user:
            return obj.notif_event_user.email
        return obj.notif_global_user.email if obj.notif_global_user else 'Unknown'

class NotificationDetailSerializer(serializers.ModelSerializer):
    """Full notification serializer with all details"""
    recipient = serializers.SerializerMethodField()
    event_name = serializers.CharField(source='notif_event.evnt_name', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'notif_id',
            'notif_type',
            'notif_title',
            'notif_message',
            'notif_description',
            'notif_priority',
            'notif_status',
            'notif_data',
            'notif_action_url',
            'notif_created_at',
            'notif_read_at',
            'notif_sent_at',
            'notif_expires_at',
            'recipient',
            'event_name'
        ]
    
    def get_recipient(self, obj):
        """Get recipient full details"""
        if obj.notif_event_user:
            return {
                'type': 'event_user',
                'email': obj.notif_event_user.email,
                'name': f"{obj.notif_event_user.first_name} {obj.notif_event_user.last_name}".strip()
            }
        if obj.notif_global_user:
            return {
                'type': 'global_user',
                'email': obj.notif_global_user.email
                # 'username': obj.notif_global_user.
            }
        return None

class BudgetNotificationSerializer(serializers.ModelSerializer):
    """Budget notification with storage details"""
    notification = NotificationDetailSerializer(source='notif', read_only=True)
    storage_used_gb = serializers.SerializerMethodField()
    storage_limit_gb = serializers.SerializerMethodField()
    
    class Meta:
        model = BudgetNotification
        fields = [
            'bdgt_notif_id',
            'bdgt_usage_percentage',
            'bdgt_threshold_percentage',
            'storage_used_gb',
            'storage_limit_gb',
            'bdgt_created_at',
            'notification'
        ]
    
    def get_storage_used_gb(self, obj):
        """Convert bytes to GB"""
        return round(obj.bdgt_storage_used_bytes / (1024**3), 2)
    
    def get_storage_limit_gb(self, obj):
        """Convert bytes to GB"""
        return round(obj.bdgt_storage_limit_bytes / (1024**3), 2)

class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """User notification preferences"""
    
    class Meta:
        model = NotificationPreference
        fields = [
            'notif_pref_email_enabled',
            'notif_pref_in_app_enabled',
            'notif_pref_budget_alerts',
            'notif_pref_event_updates',
            'notif_pref_download_summary',
            'notif_pref_system_alerts',
            'notif_pref_quiet_hours_start',
            'notif_pref_quiet_hours_end'
        ]

class NotificationStatsSerializer(serializers.Serializer):
    """Notification statistics"""
    total = serializers.IntegerField()
    unread = serializers.IntegerField()
    by_priority = serializers.DictField()
    by_type = serializers.DictField()
    recent = NotificationListSerializer(many=True)

class NotificationCreateSerializer(serializers.ModelSerializer):
    """Create notification (admin/service use)"""
    
    class Meta:
        model = Notification
        fields = [
            'notif_event_user',
            'notif_global_user',
            'notif_type',
            'notif_title',
            'notif_message',
            'notif_description',
            'notif_priority',
            'notif_data',
            'notif_action_url',
            'notif_expires_at'
        ]
        
    def validate(self, data):
        """Ensure either event_user or global_user is provided"""
        if not data.get('notif_event_user') and not data.get('notif_global_user'):
            raise serializers.ValidationError(
                "Either notif_event_user or notif_global_user must be provided."
            )
        return data
