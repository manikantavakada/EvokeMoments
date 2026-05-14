from celery import shared_task
import logging
from django.utils import timezone
from django.db.models import Q
from decimal import Decimal

from apps.dashboard.models import EventAnalytics
from apps.users.models import User
from .services import (
    NotificationService,
    BudgetNotificationService,
    EventNotificationService,
    DailyDigestService,
    NotificationPreferenceService
)
from .models import Notification, NotificationStatus

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def send_notification_task(self, notification_id):
    """
    Async task to send notification
    Handles email, SMS, push notifications
    
    Args:
        notification_id: ID of notification to send
    """
    try:
        notification = Notification.objects.get(notif_id=notification_id)
        
        # Check recipient preference
        user = notification.notif_event_user or notification.notif_global_user
        
        if not NotificationPreferenceService.should_send_notification(
            user, 
            notification.notif_type
        ):
            logger.info(f"Notification {notification_id} skipped due to preferences")
            return
        
        # Mark as sent
        notification.notif_sent_at = timezone.now()
        notification.notif_status = NotificationStatus.SENT
        notification.save(update_fields=['notif_sent_at', 'notif_status'])
        
        # TODO: Implement actual email/push sending here
        # send_email_notification(notification)
        # send_push_notification(notification)
        
        logger.info(f"Notification {notification_id} sent successfully")
    
    except Notification.DoesNotExist:
        logger.error(f"Notification {notification_id} not found")
    except Exception as exc:
        logger.error(f"Error sending notification {notification_id}: {str(exc)}")
        # Retry with exponential backoff
        self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@shared_task
def check_budget_alerts():
    """
    Periodic task to check storage budgets
    Creates notifications when users exceed thresholds
    
    Run every hour: celery beat scheduled task
    """
    try:
        users = User.objects.all()
        
        for user in users:
            try:
                # Get user's storage stats
                analytics = EventAnalytics.objects.filter(
                    enal_event__created_by=user  # Adjust based on your model
                ).aggregate(
                    total_storage=models.Sum('enal_storage_used_bytes')
                )
                
                storage_used = analytics.get('total_storage', 0) or 0
                storage_limit = user.get_storage_limit()  # Implement this method
                
                if storage_limit and storage_used > 0:
                    BudgetNotificationService.check_and_create_budget_notification(
                        user,
                        storage_used,
                        storage_limit
                    )
            
            except Exception as e:
                logger.error(f"Error checking budget for user {user.id}: {str(e)}")
        
        logger.info("Budget alert check completed")
    
    except Exception as e:
        logger.error(f"Error in check_budget_alerts: {str(e)}")


@shared_task
def cleanup_expired_notifications():
    """
    Periodic task to remove/archive expired notifications
    
    Run daily: celery beat scheduled task
    """
    try:
        now = timezone.now()
        
        # Archive expired notifications
        count = (
            Notification.objects.filter(notif_expires_at__lt=now)
            .exclude(notif_status=NotificationStatus.ARCHIVED)
            .update(notif_status=NotificationStatus.ARCHIVED)
        )
        
        logger.info(f"Archived {count} expired notifications")
        
        # Optionally delete very old archived notifications (older than 90 days)
        old_date = now - timezone.timedelta(days=90)
        deleted_count, _ = Notification.objects.filter(
            notif_status=NotificationStatus.ARCHIVED,
            notif_created_at__lt=old_date
        ).delete()
        
        logger.info(f"Deleted {deleted_count} old archived notifications")
    
    except Exception as e:
        logger.error(f"Error in cleanup_expired_notifications: {str(e)}")


@shared_task
def send_daily_digest(user_id=None):
    """
    Periodic task to send daily digest notifications
    
    Args:
        user_id: Specific user ID or None for all users
    
    Run daily at 6 AM: celery beat scheduled task
    """
    try:
        from datetime import timedelta
        
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        
        users_query = User.objects.all()
        if user_id:
            users_query = users_query.filter(id=user_id)
        
        for user in users_query:
            try:
                pref = NotificationPreferenceService.get_or_create_preference(
                    global_user=user
                )
                
                # Check if user has daily digest enabled
                if pref and not pref.notif_pref_download_summary:
                    continue
                
                # Create digest notification
                notif = DailyDigestService.create_daily_summary(
                    user,
                    yesterday,
                    today
                )
                
                if notif:
                    # Send async
                    send_notification_task.delay(notif.notif_id)
            
            except Exception as e:
                logger.error(f"Error sending digest for user {user.id}: {str(e)}")
        
        logger.info(f"Daily digest sent to {users_query.count()} users")
    
    except Exception as e:
        logger.error(f"Error in send_daily_digest: {str(e)}")


@shared_task
def notify_indexing_complete(event_id):
    """
    Task to notify users when event indexing completes
    
    Args:
        event_id: ID of event that completed indexing
    """
    try:
        from apps.events.models import Events, EventUser
        
        event = Events.objects.get(evnt_id=event_id)
        
        # Notify all users subscribed to this event
        event_users = EventUser.objects.filter(
            # Adjust based on your model relationships
        )
        
        for user in event_users:
            notif = EventNotificationService.notify_indexing_complete(event, user)
            if notif:
                send_notification_task.delay(notif.notif_id)
    
    except Exception as e:
        logger.error(f"Error notifying indexing complete: {str(e)}")


@shared_task
def bulk_create_notifications(notification_data_list):
    """
    Create multiple notifications in bulk
    
    Args:
        notification_data_list: List of notification dicts
    """
    try:
        created_notifications = []
        
        for data in notification_data_list:
            try:
                notif = NotificationService.create_notification(**data)
                if notif:
                    created_notifications.append(notif.notif_id)
                    send_notification_task.delay(notif.notif_id)
            except Exception as e:
                logger.error(f"Error creating notification: {str(e)}")
        
        logger.info(f"Created {len(created_notifications)} notifications")
        return created_notifications
    
    except Exception as e:
        logger.error(f"Error in bulk_create_notifications: {str(e)}")
