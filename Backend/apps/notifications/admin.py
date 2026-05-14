from django.contrib import admin
from .models import (
    Notification,
    BudgetNotification,
    NotificationPreference,
    NotificationTemplate
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'notif_id',
        'notif_type',
        'notif_title',
        'notif_priority',
        'notif_status',
        'notif_created_at'
    ]
    list_filter = [
        'notif_type',
        'notif_priority',
        'notif_status',
        'notif_created_at'
    ]
    search_fields = [
        'notif_title',
        'notif_message',
        'notif_event_user__email',
        'notif_global_user__email'
    ]
    readonly_fields = [
        'notif_id',
        'notif_created_at',
        'notif_sent_at',
        'notif_read_at'
    ]
    fieldsets = (
        ('Identification', {
            'fields': ('notif_id', 'notif_type', 'notif_priority', 'notif_status')
        }),
        ('Recipient', {
            'fields': ('notif_event_user', 'notif_global_user')
        }),
        ('Content', {
            'fields': ('notif_title', 'notif_message', 'notif_description', 'notif_action_url')
        }),
        ('Related', {
            'fields': ('notif_event',)
        }),
        ('Data', {
            'fields': ('notif_data',)
        }),
        ('Timestamps', {
            'fields': ('notif_created_at', 'notif_sent_at', 'notif_read_at', 'notif_expires_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(BudgetNotification)
class BudgetNotificationAdmin(admin.ModelAdmin):
    list_display = [
        'bdgt_notif_id',
        'bdgt_user',
        'bdgt_usage_percentage',
        'bdgt_threshold_percentage',
        'bdgt_created_at'
    ]
    list_filter = [
        'bdgt_threshold_percentage',
        'bdgt_created_at'
    ]
    search_fields = [
        'bdgt_user__email',
        'bdgt_user__username'
    ]
    readonly_fields = [
        'bdgt_notif_id',
        'bdgt_created_at'
    ]


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = [
        'notif_pref_id',
        'get_user',
        'notif_pref_email_enabled',
        'notif_pref_in_app_enabled',
        'notif_pref_budget_alerts'
    ]
    list_filter = [
        'notif_pref_email_enabled',
        'notif_pref_in_app_enabled',
        'notif_pref_budget_alerts'
    ]
    readonly_fields = [
        'notif_pref_created_at',
        'notif_pref_updated_at'
    ]
    fieldsets = (
        ('Recipient', {
            'fields': ('notif_pref_event_user', 'notif_pref_global_user')
        }),
        ('Preferences', {
            'fields': (
                'notif_pref_email_enabled',
                'notif_pref_in_app_enabled',
                'notif_pref_budget_alerts',
                'notif_pref_event_updates',
                'notif_pref_download_summary',
                'notif_pref_system_alerts'
            )
        }),
        ('Quiet Hours', {
            'fields': (
                'notif_pref_quiet_hours_start',
                'notif_pref_quiet_hours_end'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('notif_pref_created_at', 'notif_pref_updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_user(self, obj):
        """Get user display"""
        if obj.notif_pref_event_user:
            return obj.notif_pref_event_user.email
        return obj.notif_pref_global_user.email if obj.notif_pref_global_user else 'Unknown'
    get_user.short_description = 'User'


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'tmpl_id',
        'tmpl_type',
        'tmpl_title',
        'tmpl_is_active'
    ]
    list_filter = [
        'tmpl_type',
        'tmpl_is_active',
        'tmpl_created_at'
    ]
    search_fields = [
        'tmpl_type',
        'tmpl_title',
        'tmpl_message'
    ]
    readonly_fields = [
        'tmpl_created_at',
        'tmpl_updated_at'
    ]
