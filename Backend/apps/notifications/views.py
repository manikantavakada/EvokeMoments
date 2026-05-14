import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from apps.users.models import User
from .models import Notification, NotificationStatus
from apps.utility.utility import *
from .serializers import (
    NotificationListSerializer,
    NotificationDetailSerializer,
    BudgetNotificationSerializer,
    NotificationPreferenceSerializer,
    NotificationStatsSerializer
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from .services import NotificationService, NotificationPreferenceService
from apps.tenantsidemenu.services import *
from django.db import connection
logger = logging.getLogger(__name__)


class NotificationsView(LoginRequiredMixin, View):
    login_url = settings.LOGIN_URL
    
    def get(self, request, subdomain=None):
        tenant = connection.tenant
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        notf_count = Utility().get_notifications_count(request)
        tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
        
        pageData = {
            'page_link': 'notifications',
            'sub_link': 'notifications',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'notf_count': notf_count,
            'tenant_logo':tenant_logo,
            'current_user_email': request.user.email,
            'appVersion':'1.0.0'
        }

        return sendResponseScreen(request, subdomain, 'tenant/notifications.html', pageData)
    


class NotificationListView(APIView):
    """
    GET: List notifications
    POST: Mark multiple as read (bulk action)
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        """
        Get user notifications
        
        Query Parameters:
        - status: Filter by status (pending, read, archived)
        - type: Filter by notification type
        - limit: Results limit (default: 50)
        - offset: Results offset (default: 0)
        """
        try:
            # Get current user
            user = request.user
            
            # Get filters
            status_filter = request.query_params.get('status')
            notification_type = request.query_params.get('type')
            limit = int(request.query_params.get('limit', 50))
            offset = int(request.query_params.get('offset', 0))
            
            # Fetch notifications
            notifications = NotificationService.get_notifications(
                global_user=user,
                status_filter=status_filter,
                notification_type=notification_type,
                limit=limit,
                offset=offset
            )
            
            serializer = NotificationListSerializer(notifications, many=True)
            
            # Get unread count
            unread_count = NotificationService.get_unread_count(global_user=user)
            
            return Response({
                'success': True,
                'data': serializer.data,
                'unread_count': unread_count,
                'total': NotificationService.get_notifications(
                    global_user=user,
                    status_filter=status_filter,
                    notification_type=notification_type,
                    limit=999999
                ).count()
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Error listing notifications: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to fetch notifications'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def post(self, request, *args, **kwargs):
        """Mark multiple notifications as read"""
        try:
            notification_ids = request.data.get('notification_ids', [])
            
            if not notification_ids:
                return Response(
                    {'success': False, 'error': 'No notification IDs provided'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            count = Notification.objects.filter(
                Q(notif_global_user=request.user) | Q(notif_event_user__email=request.user.email),
                notif_id__in=notification_ids,
            ).update(notif_status=NotificationStatus.READ)
            
            return Response({
                'success': True,
                'message': f'Marked {count} notifications as read'
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Error marking notifications as read: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to update notifications'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class NotificationDetailView(APIView):
    """
    GET: Get notification detail
    PUT: Mark as read
    DELETE: Archive notification
    """
    # permission_classes = [IsAuthenticated]
    
    def get(self, request, notif_id, *args, **kwargs):
        """Get single notification detail"""
        try:
            notification = Notification.objects.get(
                notif_id=notif_id,
                notif_global_user=request.user
            )
            
            serializer = NotificationDetailSerializer(notification)
            return Response(
                {'success': True, 'data': serializer.data},
                status=status.HTTP_200_OK
            )
        
        except Notification.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Notification not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error fetching notification: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to fetch notification'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def put(self, request, notif_id, *args, **kwargs):
        """Mark notification as read"""
        try:
            success = NotificationService.mark_as_read(notif_id, request.user)
            
            if success:
                return Response(
                    {'success': True, 'message': 'Notification marked as read'},
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'success': False, 'error': 'Notification not found or unauthorized'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            logger.error(f"Error updating notification: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to update notification'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def delete(self, request, notif_id, *args, **kwargs):
        """Archive notification"""
        try:
            notification = Notification.objects.get(
                notif_id=notif_id,
                notif_global_user=request.user
            )
            notification.mark_as_archived()
            
            return Response(
                {'success': True, 'message': 'Notification archived'},
                status=status.HTTP_200_OK
            )
        
        except Notification.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Notification not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error archiving notification: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to archive notification'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class NotificationStatsView(APIView):
    """Get notification statistics"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        """Get notification stats"""
        try:
            stats = NotificationService.get_notification_stats(global_user=request.user)
            
            if not stats:
                return Response(
                    {'success': False, 'error': 'Could not fetch statistics'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            return Response(
                {'success': True, 'data': stats},
                status=status.HTTP_200_OK
            )
        
        except Exception as e:
            logger.error(f"Error fetching notification stats: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to fetch statistics'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class NotificationMarkAllReadView(APIView):
    """Mark all notifications as read"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        """Mark all as read"""
        try:
            count = NotificationService.mark_all_as_read(global_user=request.user)
            
            return Response(
                {'success': True, 'message': f'Marked {count} notifications as read'},
                status=status.HTTP_200_OK
            )
        
        except Exception as e:
            logger.error(f"Error marking all as read: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to update notifications'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class NotificationPreferenceView(APIView):
    """Get and update notification preferences"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, *args, **kwargs):
        """Get user preferences"""
        try:
            pref = NotificationPreferenceService.get_or_create_preference(
                global_user=request.user
            )
            
            if not pref:
                return Response(
                    {'success': False, 'error': 'Could not load preferences'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            serializer = NotificationPreferenceSerializer(pref)
            return Response(
                {'success': True, 'data': serializer.data},
                status=status.HTTP_200_OK
            )
        
        except Exception as e:
            logger.error(f"Error fetching preferences: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to fetch preferences'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def put(self, request, *args, **kwargs):
        """Update notification preferences"""
        try:
            pref = NotificationPreferenceService.get_or_create_preference(
                global_user=request.user
            )
            
            if not pref:
                return Response(
                    {'success': False, 'error': 'Could not load preferences'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            serializer = NotificationPreferenceSerializer(pref, data=request.data, partial=True)
            
            if serializer.is_valid():
                serializer.save()
                return Response(
                    {'success': True, 'data': serializer.data},
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'success': False, 'errors': serializer.errors},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        except Exception as e:
            logger.error(f"Error updating preferences: {str(e)}")
            return Response(
                {'success': False, 'error': 'Failed to update preferences'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class NotificationViewController(APIView):
    
    def __init__(self):
        self.service = NotificationService()
        self.utility = Utility()
        self.log =logging.getLogger(__name__)
        
    def get(self, request, api_version=None , subRoute=None, subdomain =None):
        try:
            pass
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request, subRoute):
        try:
            if subRoute =='admin-notitications-tabledata':
                return self.service.admin_notifications_tabledata(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(admin user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
    
    def put(self, request, subRoute):
        try:
            payload = request.data
            if subRoute =='change_nofication_status':
                return self.service.change_notitication_status(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(admin user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
    
    def patch(self, request, subRoute):
        try:
            payload = request.data
            
            if subRoute =='reset_password':
                return self.service.reset_admin_password(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(admin user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
            
    def delete(self, request, subRoute):
        try:
            payload = request.data
            
            if subRoute =='delete_admin_user':
                return self.service.delete_admin_user(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(admin user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
