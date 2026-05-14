# apps/dashboard/services.py

import logging
from rest_framework.response import Response
from rest_framework import status
from django.db.models import F, Sum, Count, Q
from django.core.cache import cache
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

from apps.utility.utility import Utility
from apps.events.models import Events, Photos, EventUser
from tenant_users.permissions.models import UserTenantPermissions
from .models import (
    PhotoDownloadLog,
    EventAnalytics,
    TenantDashboardStats,
    DailyDownloadStats
)
logger = logging.getLogger(__name__)

class dashboardServices:
    """
    Dashboard Service Layer
    
    Handles all business logic for dashboard operations:
    - Fetching dashboard metrics
    - Calculating statistics
    - Generating chart data
    - Caching and performance optimization
    """

    # Cache configuration
    CACHE_TTL = 5 * 60  # 5 minutes
    CACHE_KEY_HOME = 'dashboard:home'
    CACHE_KEY_DETAIL = 'dashboard:detail'
    CACHE_KEY_DAILY = 'dashboard:daily'
    CACHE_KEY_EVENTS = 'dashboard:events'

    def __init__(self):
        self.utility = Utility()
        self.log = logging.getLogger(__name__)

    def get_dashboard_counts(self, request, from_date=None, to_date=None):
        """
        Get dashboard home data (5 cards)
        
        Query Parameters:
        - from_date: Start date (YYYY-MM-DD)
        - to_date: End date (YYYY-MM-DD)
        
        Returns:
        {
            "status": "success",
            "message": "Dashboard data fetched successfully",
            "data": {
                "events_count": 45,
                "photos_uploaded_count": 1250,
                "admin_users_count": 5,
                "registered_users_count": 320,
                "storage": {
                    "used_gb": 45.2,
                    "available_gb": 54.8,
                    "total_gb": 100.0,
                    "used_percentage": 45.2
                },
                "cards": [
                    {
                        "card_type": "events",
                        "label": "Events",
                        "count": 45,
                        "icon": "calendar"
                    },
                    ...
                ],
                "last_updated": "2025-02-17T10:30:00Z"
            }
        }
        """
        try:
            # Base Querysets
            events_qs = Events.objects.all()
            photos_qs = Photos.objects.all()
            admin_users_qs = UserTenantPermissions.objects.all()
            registered_users_qs = EventUser.objects.all()

            # Apply date filters if provided
            if from_date:
                try:
                    if isinstance(from_date, str):
                        from_date = datetime.strptime(from_date, '%Y-%m-%d').date()
                    events_qs = events_qs.filter(evnt_created__date__gte=from_date)
                    photos_qs = photos_qs.filter(phot_uploaded_at__date__gte=from_date)
                    admin_users_qs = admin_users_qs.filter(created_at__date__gte=from_date)
                    registered_users_qs = registered_users_qs.filter(date_joined__date__gte=from_date)
                except Exception as e:
                    self.log.warning(f'Error parsing from_date: {str(e)}')

            if to_date:
                try:
                    if isinstance(to_date, str):
                        to_date = datetime.strptime(to_date, '%Y-%m-%d').date()
                    events_qs = events_qs.filter(evnt_created__date__lte=to_date)
                    photos_qs = photos_qs.filter(phot_uploaded_at__date__lte=to_date)
                    admin_users_qs = admin_users_qs.filter(created_at__date__lte=to_date)
                    registered_users_qs = registered_users_qs.filter(date_joined__date__lte=to_date)
                except Exception as e:
                    self.log.warning(f'Error parsing to_date: {str(e)}')

            # Get counts
            events_count = events_qs.count()
            photos_count = photos_qs.count()
            admin_users_count = admin_users_qs.count()
            registered_users_count = registered_users_qs.count()
            
            
            # Storage calculation should come from uploaded photo file sizes.
            # Some tenant schemas do not have the newer event-level storage column.
            size_used_bytes = photos_qs.aggregate(
                total=Sum('phot_filesize')
            )['total'] or 0

            # Tenant quota (default: 100 GB - adjust as needed)
            TOTAL_QUOTA_BYTES = 100 * 1024 * 1024 * 1024
            
            size_available_bytes = max(TOTAL_QUOTA_BYTES - size_used_bytes, 0)
            
            # Convert to GB
            used_gb = self.utility.bytes_to_gb(size_used_bytes)
            
            available_gb = self.utility.bytes_to_gb(size_available_bytes)
            total_gb = self.utility.bytes_to_gb(TOTAL_QUOTA_BYTES)
            used_percentage = round((size_used_bytes / TOTAL_QUOTA_BYTES) * 100, 2) if TOTAL_QUOTA_BYTES else 0

            # Build cards array
            cards = [
                {
                    'card_type': 'events',
                    'label': 'Events',
                    'count': events_count,
                    'icon': 'calendar'
                },
                {
                    'card_type': 'photos',
                    'label': 'Photos',
                    'count': photos_count,
                    'icon': 'image'
                },
                {
                    'card_type': 'admin_users',
                    'label': 'Admin Users',
                    'count': admin_users_count,
                    'icon': 'shield'
                },
                {
                    'card_type': 'registered_users',
                    'label': 'Registered Users',
                    'count': registered_users_count,
                    'icon': 'users'
                },
                {
                    'card_type': 'storage',
                    'label': 'Storage Used',
                    'count': round(used_gb, 2),
                    'icon': 'database',
                    'unit': 'GB'
                }
            ]

            # Response
            response_data = {
                "events_count": events_count,
                "photos_uploaded_count": photos_count,
                "admin_users_count": admin_users_count,
                "registered_users_count": registered_users_count,
                "storage": {
                    "used_gb": round(used_gb, 2),
                    "available_gb": round(available_gb, 2),
                    "total_gb": round(total_gb, 2),
                    "used_percentage": used_percentage
                },
                "cards": cards,
                "last_updated": timezone.now().isoformat()
            }

            return Response({
                "status": "success",
                "message": "Dashboard data fetched successfully",
                "data": response_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to load dashboard data",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            

    def get_dashboard_detail(self, request, from_date=None, to_date=None, days=30):
        """
        Get complete dashboard (cards + both graphs)
        
        Returns: cards + daily_downloads + event_downloads
        """
        try:
            # Get home data
            home_response = self.get_dashboard_counts(request, from_date, to_date)
            if home_response.status_code != 200:
                return home_response
            
            home_data = home_response.data.get('data', {})

            # Get daily downloads
            daily_response = self.get_daily_downloads(request, days)
            if daily_response.status_code != 200:
                return daily_response
            
            daily_data = daily_response.data.get('data', [])

            # Get event downloads
            events_response = self.get_event_downloads(request)
            if events_response.status_code != 200:
                return events_response
            
            events_data = events_response.data.get('data', [])

            response_data = {
                **home_data,
                'daily_downloads': daily_data,
                'event_downloads': events_data
            }

            return Response({
                "status": "success",
                "message": "Dashboard detail fetched successfully",
                "data": response_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to load dashboard detail",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get_daily_downloads(self, request, days=30):
        """
        Get daily download statistics for chart
        
        Returns array of daily download counts for the last N days
        Uses PhotoDownloadLog model with column names: phdl_event, phdl_downloaded_at
        """
        try:
            # Validate days parameter
            try:
                days = int(days)
                if days < 1 or days > 365:
                    days = 30
            except (ValueError, TypeError):
                days = 30

            # Calculate date range
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=days)

            # Fetch downloads from PhotoDownloadLog - aggregated by date
            # Group by date and event, count downloads
            downloads_qs = PhotoDownloadLog.objects.filter(
                phdl_downloaded_at__date__gte=start_date,
                phdl_downloaded_at__date__lte=end_date
            ).extra(
                select={'date': 'DATE(phdl_downloaded_at)'}
            ).values('date').annotate(
                total_downloads=Count('phdl_id')
            ).order_by('date')

            # Format response
            daily_data = [
                {
                    'date': stat['date'].isoformat(),
                    'date_str': stat['date'].strftime('%Y-%m-%d'),
                    'total_downloads': stat['total_downloads'] or 0
                }
                for stat in downloads_qs
            ]

            # Fill missing dates with 0
            all_dates = []
            current_date = start_date
            while current_date <= end_date:
                all_dates.append(current_date)
                current_date += timedelta(days=1)

            # Create dict from fetched data for quick lookup
            data_dict = {item['date']: item for item in daily_data}

            # Build complete daily data with missing dates
            complete_daily_data = []
            for date in all_dates:
                date_str = date.isoformat()
                if date_str in data_dict:
                    complete_daily_data.append(data_dict[date_str])
                else:
                    complete_daily_data.append({
                        'date': date_str,
                        'date_str': date.strftime('%Y-%m-%d'),
                        'total_downloads': 0
                    })

            return Response({
                "status": "success",
                "message": "Daily downloads fetched successfully",
                "data": complete_daily_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to load daily downloads",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get_event_downloads(self, request):
        """
        Get event-wise download statistics for chart
        
        Uses EventAnalytics model with columns:
        - enal_event (ForeignKey to Events)
        - enal_total_downloads
        - enal_total_photos
        """
        try:
            # Fetch event stats from EventAnalytics model
            event_stats = EventAnalytics.objects.select_related('enal_event').values(
                'enal_event__evnt_id',
                'enal_event__evnt_name',
                'enal_total_downloads',
                'enal_total_photos'
            ).order_by('-enal_total_downloads')

            # Format response
            event_data = [
                {
                    'event_id': stat['enal_event__evnt_id'],
                    'event_name': stat['enal_event__evnt_name'] or 'Unknown Event',
                    'total_downloads': stat['enal_total_downloads'] or 0,
                    'total_photos': stat['enal_total_photos'] or 0
                }
                for stat in event_stats
            ]

            return Response({
                "status": "success",
                "message": "Event downloads fetched successfully",
                "data": event_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to load event downloads",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get_dashboard_graphs(self, request, days=30):
        """
        Get both graphs (daily + event-wise) in one call
        
        Optimized for single request with all chart data
        """
        try:
            # Fetch both in parallel via separate calls
            daily_response = self.get_daily_downloads(request, days)
            if daily_response.status_code != 200:
                return daily_response

            events_response = self.get_event_downloads(request)
            if events_response.status_code != 200:
                return events_response

            response_data = {
                'daily_downloads': daily_response.data.get('data', []),
                'event_downloads': events_response.data.get('data', [])
            }

            return Response({
                "status": "success",
                "message": "Dashboard graphs fetched successfully",
                "data": response_data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to load dashboard graphs",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def refresh_dashboard_stats(self, request):
        """
        Force recalculation of all dashboard statistics
        
        Updates TenantDashboardStats by aggregating from:
        - Events table (evnt_id)
        - Photos table (phot_filesize)
        - EventAnalytics table (enal_total_downloads, enal_total_photos)
        - UserTenantPermissions (admin users)
        - EventUser (registered users)
        """
        try:
            self.log.info('Refreshing dashboard stats')

            # Aggregate from EventAnalytics
            event_stats = EventAnalytics.objects.aggregate(
                total_events=Count('enal_event'),
                total_photos=Sum('enal_total_photos'),
                total_downloads=Sum('enal_total_downloads'),
                total_registered_users=Sum('enal_total_registered_users'),
                total_storage_bytes=Sum('enal_storage_used_bytes')
            )

            # Get admin users count
            admin_users_count = UserTenantPermissions.objects.count()

            # Update or create TenantDashboardStats
            dashboard_stats, created = TenantDashboardStats.objects.get_or_create(tdbs_id=1)
            
            dashboard_stats.tdbs_total_events = event_stats.get('total_events', 0) or 0
            dashboard_stats.tdbs_total_photos = event_stats.get('total_photos', 0) or 0
            dashboard_stats.tdbs_total_downloads = event_stats.get('total_downloads', 0) or 0
            dashboard_stats.tdbs_total_registered_users = event_stats.get('total_registered_users', 0) or 0
            dashboard_stats.tdbs_total_storage_bytes = event_stats.get('total_storage_bytes', 0) or 0
            dashboard_stats.tdbs_total_admin_users = admin_users_count
            dashboard_stats.save()

            self.log.info(f'Dashboard stats refreshed successfully')

            # Return refreshed data
            return self.get_dashboard_counts(request)

        except Exception as e:
            logger.error("Dashboard API error: %s", str(e), exc_info=True)
            return Response({
                "status": "error",
                "message": "Failed to refresh dashboard statistics",
                "devMsg": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            
    
        
