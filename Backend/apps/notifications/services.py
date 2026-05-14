import logging
from django.utils import timezone
from django.db.models import Q, Count
from decimal import Decimal
from datetime import timedelta
from rest_framework.response import Response
from rest_framework import status
from .serializers import *
from apps.events.models import EventUser, Events
from apps.users.models import User
from .models import (
    Notification,
    BudgetNotification,
    NotificationPreference,
    NotificationTemplate,
    NotificationType,
    NotificationPriority,
    NotificationStatus
)
from django.shortcuts import get_object_or_404
from django_tenants.utils import schema_context

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Core service for managing notifications
    Handles creation, retrieval, and status updates
    """
    
    @staticmethod
    def send(
        *,
        notif_type,
        global_user=None,
        tenant=None,
        event_user=None,
        event=None,
        context=None,
        extra_data=None,
        status="sent"
    ):
        """
        Send a notification inside the tenant schema.
        """
        if not tenant:
            raise ValueError("Tenant must be provided to send tenant-specific notifications.")

        with schema_context(tenant.schema_name):
            
            template = NotificationTemplate.objects.filter(
                tmpl_type=notif_type,
                tmpl_is_active=True
            ).first()

            if not template:
                return None

            content = template.render(context or {})

            return Notification.objects.create(
                notif_event_user=event_user,
                notif_global_user=global_user,  # global_user from public schema
                notif_event=event,
                notif_type=template.tmpl_type,
                notif_title=content["title"],
                notif_message=content["message"],
                notif_description=content.get("description"),
                notif_priority=template.tmpl_default_priority,
                notif_status=status,
                notif_data=extra_data or {}
            )
            
    @staticmethod
    def exists(*, notif_type, global_user, extra_data=None, tenant=None):
        """
        Check if a notification already exists in the tenant schema.
        """
        if not tenant:
            raise ValueError("Tenant must be provided for existence check.")

        with schema_context(tenant.schema_name):
            qs = Notification.objects.filter(
                notif_type=notif_type,
                notif_global_user_id=global_user.id  # use public user ID
            )
            if extra_data:
                for k, v in extra_data.items():
                    qs = qs.filter(**{f"notif_data__{k}": v})

            return qs.exists()
    
    @staticmethod
    def create_notification(
        notification_type,
        title,
        message,
        event_user=None,
        global_user=None,
        event=None,
        priority=NotificationPriority.MEDIUM,
        description='',
        data=None,
        action_url='',
        expires_at=None
    ):
        """
        Create a new notification
        
        Args:
            notification_type: NotificationType choice
            title: Notification title
            message: Notification message
            event_user: EventUser recipient (optional)
            global_user: GlobalUser recipient (optional)
            event: Related event (optional)
            priority: NotificationPriority choice
            description: Extended description
            data: JSON data dict
            action_url: URL to navigate on click
            expires_at: Expiration datetime
        
        Returns:
            Notification instance or None
        """
        try:
            if not event_user and not global_user:
                logger.error("create_notification: Must provide event_user or global_user")
                return None
            
            notification = Notification.objects.create(
                notif_event_user=event_user,
                notif_global_user=global_user,
                notif_type=notification_type,
                notif_title=title,
                notif_message=message,
                notif_description=description,
                notif_priority=priority,
                notif_event=event,
                notif_data=data or {},
                notif_action_url=action_url,
                notif_expires_at=expires_at
            )
            
            logger.info(f"Created notification {notification.notif_id} ({notification_type})")
            return notification
        
        except Exception as e:
            logger.error(f"Error creating notification: {str(e)}")
            return None
    
    @staticmethod
    def get_unread_count(event_user=None, global_user=None):
        """Get count of unread notifications"""
        query = Q(notif_status=NotificationStatus.PENDING)
        
        if event_user:
            query &= Q(notif_event_user=event_user)
        elif global_user:
            query &= Q(notif_global_user=global_user)
        else:
            return 0
        
        return Notification.objects.filter(query).count()
    
    @staticmethod
    def get_notifications(
        event_user=None,
        global_user=None,
        status_filter=None,
        notification_type=None,
        limit=50,
        offset=0
    ):
        """
        Retrieve notifications for a user
        
        Args:
            event_user: Filter by EventUser
            global_user: Filter by GlobalUser
            status_filter: Filter by status (list of statuses)
            notification_type: Filter by type
            limit: Results limit
            offset: Results offset
        
        Returns:
            QuerySet of notifications
        """
        query = Q()
        
        if event_user:
            query &= Q(notif_event_user=event_user)
        elif global_user:
            query &= Q(notif_global_user=global_user)
        else:
            return Notification.objects.none()
        
        if status_filter:
            if isinstance(status_filter, list):
                query &= Q(notif_status__in=status_filter)
            else:
                query &= Q(notif_status=status_filter)
        
        if notification_type:
            query &= Q(notif_type=notification_type)
        
        # Filter out expired notifications
        query &= Q(notif_expires_at__isnull=True) | Q(notif_expires_at__gt=timezone.now())
        
        results = Notification.objects.filter(query).order_by('-notif_created_at')[offset:offset+limit]
        return results
    
    @staticmethod
    def mark_as_read(notification_id, user=None):
        """Mark notification as read"""
        try:
            notification = Notification.objects.get(notif_id=notification_id)
            
            # Verify ownership
            if user:
                if hasattr(user, 'eventuser_ptr'):  # EventUser
                    if notification.notif_event_user != user:
                        return False
                elif hasattr(user, 'usertenantpermissions'):  # GlobalUser
                    if notification.notif_global_user != user:
                        return False
            
            notification.mark_as_read()
            
            return True
        
        except Notification.DoesNotExist:
            return False
    
    @staticmethod
    def mark_all_as_read(event_user=None, global_user=None):
        """Mark all notifications as read"""
        query = Q(notif_status=NotificationStatus.PENDING)
        
        if event_user:
            query &= Q(notif_event_user=event_user)
        elif global_user:
            query &= Q(notif_global_user=global_user)
        else:
            return 0
        
        count = Notification.objects.filter(query).update(
            notif_status=NotificationStatus.READ,
            notif_read_at=timezone.now()
        )
        return count
    
    @staticmethod
    def get_notification_stats(event_user=None, global_user=None):
        """Get notification statistics"""
        query = Q()
        
        if event_user:
            query &= Q(notif_event_user=event_user)
        elif global_user:
            query &= Q(notif_global_user=global_user)
        else:
            return None
        
        total = Notification.objects.filter(query).count()
        unread = Notification.objects.filter(
            query & Q(notif_status=NotificationStatus.PENDING)
        ).count()
        
        by_priority = dict(
            Notification.objects.filter(query).values('notif_priority').annotate(
                count=Count('notif_id')
            ).values_list('notif_priority', 'count')
        )
        
        by_type = dict(
            Notification.objects.filter(query).values('notif_type').annotate(
                count=Count('notif_id')
            ).values_list('notif_type', 'count')
        )
        
        return {
            'total': total,
            'unread': unread,
            'by_priority': by_priority,
            'by_type': by_type
        }
   
    def admin_notifications_tabledata(self, request):
        try:
            user = request.user
    
            draw = int(request.data.get("draw", 1))
            start = int(request.data.get("start", 0))
            length = int(request.data.get("length", 10))

            ordering_idx = int(request.data.get("order[0][column]", 0))
            ordering_col = request.data.get(f"columns[{ordering_idx}][data]", "notif_created_at")
            ordering_dir = request.data.get("order[0][dir]", "desc")

            # Column search
            search_type = request.data.get("columns[0][search][value]")
            search_title = request.data.get("columns[1][search][value]")
            search_message = request.data.get("columns[2][search][value]")
            search_event = request.data.get("columns[3][search][value]")

            # Base queryset (USER WISE)
            queryset = Notification.objects.filter(
                Q(notif_global_user=user) 
            ).select_related(
                "notif_global_user"
            )

            total_count = queryset.count()

            # Filtering
            if search_type:
                queryset = queryset.filter(notif_type__icontains=search_type)

            if search_title:
                queryset = queryset.filter(notif_title__icontains=search_title)

            if search_message:
                queryset = queryset.filter(notif_message__icontains=search_message)

            if search_event:
                queryset = queryset.filter(
                    notif_event__event_name__icontains=search_event
                )

            filtered_count = queryset.count()

            # Ordering
            allowed_columns = [
                "notif_type",
                "notif_title",
                "notif_message",
                "notif_priority",
                "notif_status",
                "notif_created_at"
            ]

            if ordering_col not in allowed_columns:
                ordering_col = "notif_created_at"

            if ordering_dir == "desc":
                ordering_col = f"-{ordering_col}"

            queryset = queryset.order_by(ordering_col)

            # Pagination
            queryset = queryset[start:start + length]

            serializer = NotificationListSerializer(queryset, many=True)
            
            return Response({
                "draw": draw,
                "recordsTotal": total_count,
                "recordsFiltered": filtered_count,
                "data": serializer.data
            })

        except Exception as e:
            logger.error(
                "Error in user notifications table data: %s",
                str(e),
                exc_info=True
            )
            return Response({
                "status": "error",
                "message": "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def change_notitication_status(self, request):
        try:
           
            notif_id = request.data.get("id")
            new_status = request.data.get("status")

            if not notif_id or not new_status:
                return Response({
                    "status": "error",
                    "message": "Notification id and status are required."
                }, status=status.HTTP_400_BAD_REQUEST)

            notification = get_object_or_404(Notification, pk=notif_id)

            # ✅ Validate status
            valid_statuses = [choice[0] for choice in NotificationStatus.choices]
            if new_status not in valid_statuses:
                return Response({
                    "status": "error",
                    "message": "Invalid notification status."
                }, status=status.HTTP_400_BAD_REQUEST)

            # ✅ Apply status change
            notification.notif_status = new_status

            if new_status == NotificationStatus.READ:
                notification.notif_read_at = timezone.now()

            if new_status == NotificationStatus.SENT:
                notification.notif_sent_at = timezone.now()

            if new_status == NotificationStatus.PENDING:
                notification.notif_read_at = None

            notification.save(update_fields=[
                "notif_status",
                "notif_read_at",
                "notif_sent_at"
            ])

            return Response({
                "status": "success",
                "message": "Notification status updated successfully."
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Error updating notification: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Unable to update notification. Please try again.",
                'dev':str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    
class BudgetNotificationService:
    """
    Specialized service for budget alerts and storage notifications
    """
    
    # Storage thresholds (percentages)
    THRESHOLDS = {
        75: (NotificationPriority.MEDIUM, NotificationType.BUDGET_ALERT),
        90: (NotificationPriority.HIGH, NotificationType.BUDGET_WARNING),
        100: (NotificationPriority.CRITICAL, NotificationType.BUDGET_EXCEEDED)
    }
    
    @staticmethod
    def check_and_create_budget_notification(user, storage_used_bytes, storage_limit_bytes):
        """
        Check storage usage and create budget notification if threshold exceeded
        
        Args:
            user: GlobalUser instance
            storage_used_bytes: Total storage used
            storage_limit_bytes: Storage quota limit
        
        Returns:
            BudgetNotification instance or None
        """
        try:
            if storage_limit_bytes <= 0:
                return None
            
            usage_percentage = Decimal(storage_used_bytes * 100) / Decimal(storage_limit_bytes)
            
            # Find applicable threshold
            applicable_threshold = None
            for threshold in sorted(BudgetNotificationService.THRESHOLDS.keys(), reverse=True):
                if usage_percentage >= threshold:
                    applicable_threshold = threshold
                    break
            
            if applicable_threshold is None:
                return None
            
            # Check if we already sent a notification for this threshold
            recent_budget_notif = BudgetNotification.objects.filter(
                bdgt_user=user,
                bdgt_threshold_percentage=applicable_threshold,
                bdgt_created_at__gte=timezone.now() - timedelta(hours=24)
            ).first()
            
            if recent_budget_notif:
                logger.debug(f"Budget notification for {user} at {applicable_threshold}% already sent recently")
                return None
            
            # Create notification
            priority, notif_type = BudgetNotificationService.THRESHOLDS[applicable_threshold]
            
            storage_used_gb = round(storage_used_bytes / (1024**3), 2)
            storage_limit_gb = round(storage_limit_bytes / (1024**3), 2)
            
            title_map = {
                75: "Storage Alert",
                90: "Storage Warning",
                100: "Storage Quota Exceeded"
            }
            
            title = title_map.get(applicable_threshold, "Storage Alert")
            message = f"Your storage usage is at {usage_percentage:.0f}% ({storage_used_gb}GB / {storage_limit_gb}GB)"
            
            notif = NotificationService.create_notification(
                notification_type=notif_type,
                title=title,
                message=message,
                global_user=user,
                priority=priority,
                data={
                    'storage_used_gb': float(storage_used_gb),
                    'storage_limit_gb': float(storage_limit_gb),
                    'usage_percentage': float(usage_percentage)
                },
                action_url='/settings/billing'
            )
            
            if notif:
                budget_notif = BudgetNotification.objects.create(
                    notif=notif,
                    bdgt_user=user,
                    bdgt_storage_used_bytes=storage_used_bytes,
                    bdgt_storage_limit_bytes=storage_limit_bytes,
                    bdgt_usage_percentage=usage_percentage,
                    bdgt_threshold_percentage=applicable_threshold
                )
                logger.info(f"Created budget notification for {user}: {usage_percentage:.0f}%")
                return budget_notif
        
        except Exception as e:
            logger.error(f"Error creating budget notification: {str(e)}")
        
        return None


class EventNotificationService:
    """
    Service for event-related notifications
    """
    
    @staticmethod
    def notify_event_created(event, created_by_user):
        """Notify relevant users about event creation"""
        try:
            title = f"Event Created: {event.evnt_name}"
            message = f"A new event '{event.evnt_name}' has been created"
            
            notif = NotificationService.create_notification(
                notification_type=NotificationType.EVENT_CREATED,
                title=title,
                message=message,
                global_user=created_by_user,
                event=event,
                priority=NotificationPriority.MEDIUM,
                action_url=f'/events/{event.evnt_id}/details'
            )
            return notif
        except Exception as e:
            logger.error(f"Error notifying event creation: {str(e)}")
            return None
    
    @staticmethod
    def notify_indexing_complete(event, event_user=None):
        """Notify about completed indexing"""
        try:
            title = f"Indexing Complete: {event.evnt_name}"
            message = f"Photo indexing for '{event.evnt_name}' has completed successfully"
            
            notif = NotificationService.create_notification(
                notification_type=NotificationType.INDEXING_COMPLETE,
                title=title,
                message=message,
                event_user=event_user,
                event=event,
                priority=NotificationPriority.MEDIUM,
                action_url=f'/events/{event.evnt_id}/photos'
            )
            return notif
        except Exception as e:
            logger.error(f"Error notifying indexing completion: {str(e)}")
            return None
    
    @staticmethod
    def notify_indexing_failed(event, error_message='', event_user=None):
        """Notify about failed indexing"""
        try:
            title = f"Indexing Failed: {event.evnt_name}"
            message = f"Photo indexing for '{event.evnt_name}' failed"
            
            notif = NotificationService.create_notification(
                notification_type=NotificationType.INDEXING_FAILED,
                title=title,
                message=message,
                description=error_message,
                event_user=event_user,
                event=event,
                priority=NotificationPriority.HIGH,
                action_url=f'/events/{event.evnt_id}/settings'
            )
            return notif
        except Exception as e:
            logger.error(f"Error notifying indexing failure: {str(e)}")
            return None
    
    @staticmethod
    def notify_photo_access_enabled(event, event_users_queryset):
        """Notify users when photo access is enabled"""
        try:
            title = f"Photos Available: {event.evnt_name}"
            message = f"You can now search and access your photos from '{event.evnt_name}'"
            
            notifications = []
            for user in event_users_queryset:
                notif = NotificationService.create_notification(
                    notification_type=NotificationType.ACCESS_ENABLED,
                    title=title,
                    message=message,
                    event_user=user,
                    event=event,
                    priority=NotificationPriority.MEDIUM,
                    action_url=f'/events/{event.evnt_id}/search'
                )
                if notif:
                    notifications.append(notif)
            
            logger.info(f"Notified {len(notifications)} users about access enabled for event {event.evnt_id}")
            return notifications
        except Exception as e:
            logger.error(f"Error notifying photo access enabled: {str(e)}")
            return []


class DailyDigestService:
    """
    Service for generating daily/weekly digest notifications
    """
    
    @staticmethod
    def create_daily_summary(global_user, from_date, to_date):
        """Create daily digest notification with stats"""
        try:
            from apps.dashboard.models import DailyDownloadStats
            
            # Get stats for the period
            total_downloads = DailyDownloadStats.objects.filter(
                ddls_date__range=[from_date, to_date]
            ).aggregate(total=Count('ddls_id'))['total'] or 0
            
            # Get event count
            from apps.events.models import Events
            user_events = Events.objects.filter(
                evnt_created__range=[from_date, to_date]
            ).count()
            
            title = "Daily Summary"
            message = f"You had {total_downloads} downloads across {user_events} events today"
            
            data = {
                'downloads': total_downloads,
                'events': user_events,
                'period': f"{from_date} to {to_date}"
            }
            
            notif = NotificationService.create_notification(
                notification_type=NotificationType.DAILY_SUMMARY,
                title=title,
                message=message,
                global_user=global_user,
                priority=NotificationPriority.LOW,
                data=data,
                action_url='/dashboard'
            )
            return notif
        except Exception as e:
            logger.error(f"Error creating daily summary: {str(e)}")
            return None


class NotificationPreferenceService:
    """
    Service for managing user notification preferences
    """
    
    @staticmethod
    def get_or_create_preference(event_user=None, global_user=None):
        """Get or create notification preference"""
        try:
            if event_user:
                pref, created = NotificationPreference.objects.get_or_create(
                    notif_pref_event_user=event_user
                )
            elif global_user:
                pref, created = NotificationPreference.objects.get_or_create(
                    notif_pref_global_user=global_user
                )
            else:
                return None
            
            return pref
        except Exception as e:
            logger.error(f"Error getting preference: {str(e)}")
            return None
    
    @staticmethod
    def should_send_notification(user, notification_type):
        """Check if notification should be sent based on preferences"""
        pref = NotificationPreferenceService.get_or_create_preference(
            global_user=user if isinstance(user, User) else None,
            event_user=user if isinstance(user, EventUser) else None
        )
        
        if not pref:
            return True  # Default: send
        
        if not pref.notif_pref_in_app_enabled:
            return False
        
        # Type-specific preferences
        type_pref_map = {
            NotificationType.BUDGET_ALERT: 'notif_pref_budget_alerts',
            NotificationType.BUDGET_WARNING: 'notif_pref_budget_alerts',
            NotificationType.BUDGET_EXCEEDED: 'notif_pref_budget_alerts',
            NotificationType.EVENT_CREATED: 'notif_pref_event_updates',
            NotificationType.DAILY_SUMMARY: 'notif_pref_download_summary',
            NotificationType.SYSTEM_ALERT: 'notif_pref_system_alerts',
        }
        
        pref_field = type_pref_map.get(notification_type)
        if pref_field:
            return getattr(pref, pref_field, True)
        
        return True
