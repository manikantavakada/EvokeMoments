import logging
from django.contrib.auth.views import LoginView
from django.shortcuts import render, redirect
from apps.utility.utility import sendResponseScreen
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from apps.tenantsidemenu.services import *
from django.db.models import Q
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.utility.utility import Utility
from .services import *

logger = logging.getLogger(__name__)
from django.conf import settings

class clientAdminDashboardView(LoginRequiredMixin, View):
    login_url = settings.LOGIN_URL
    
    def get(self, request, subdomain=None):
        service = SideMenuService()  
        from django.db import connection
        tenant = connection.tenant
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        notf_count = Utility().get_notifications_count(request)
        tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
        
        pageData = {
            'page_link': 'dashboard',
            'sub_link': 'dashboard',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'notf_count':notf_count,
            'tenant_logo':tenant_logo,
            'current_user_email': request.user.email,
            'appVersion':'1.0.0'
        }

        return sendResponseScreen(request, subdomain, 'tenant/dashboard.html', pageData)
    
class dashboardAPIViewController(APIView):
    def __init__(self):
        super().__init__()
        self.service = dashboardServices()
        self.utility = Utility()
        self.log = logging.getLogger(__name__)

    
    def get(self, request, api_version=None, subRoute=None, subdomain=None):
        """
        Handle GET requests for dashboard data
        
        Query Parameters:
        - from_date: Start date (YYYY-MM-DD)
        - to_date: End date (YYYY-MM-DD)
        - days: Number of days for charts (default: 30)
        
        Sub-routes:
        - get-dashboard-counts: Home dashboard (5 cards)
        - get-dashboard-detail: Complete dashboard (cards + graphs)
        - get-daily-downloads: Daily download trends
        - get-event-downloads: Event-wise comparison
        - get-dashboard-graphs: Both graphs combined
        """
        try:
            # Extract query parameters
            from_date = request.query_params.get('from_date', None)
            to_date = request.query_params.get('to_date', None)
            days = request.query_params.get('days', 30)

            # Route to appropriate handler based on subRoute
            if subRoute == 'get-dashboard-counts':
                return self.service.get_dashboard_counts(
                    request=request,
                    from_date=from_date,
                    to_date=to_date
                )

            elif subRoute == 'get-dashboard-detail':
                return self.service.get_dashboard_detail(
                    request=request,
                    from_date=from_date,
                    to_date=to_date,
                    days=days
                )

            elif subRoute == 'get-daily-downloads':
                return self.service.get_daily_downloads(
                    request=request,
                    days=days
                )

            elif subRoute == 'get-event-downloads':
                return self.service.get_event_downloads(
                    request=request
                )

            elif subRoute == 'get-dashboard-graphs':
                return self.service.get_dashboard_graphs(
                    request=request,
                    days=days
                )

            else:
                self.log.warning(f'Invalid GET subRoute: {subRoute}')
                return Response({
                    'status': 'error',
                    'message': f'GET CALL Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as err:
            self.log.error(f'Dashboard GET error: {str(err)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again (dashboard controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request, subRoute=None):
        """
        Handle POST requests for dashboard operations
        
        Sub-routes:
        - refresh-dashboard: Force recalculate all dashboard stats
        """
        try:
            payload = request.data

            if subRoute == 'refresh-dashboard':
                return self.service.refresh_dashboard_stats(
                    request=request
                )

            else:
                self.log.warning(f'Invalid POST subRoute: {subRoute}')
                return Response({
                    'status': 'error',
                    'message': f'POST CALL Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as err:
            self.log.error(f'Dashboard POST error: {str(err)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again (dashboard controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, subRoute=None):
        """
        Handle PUT requests for dashboard updates
        Currently reserved for future use
        """
        try:
            payload = request.data
            
            self.log.warning(f'PUT request to subRoute: {subRoute}')
            return Response({
                'status': 'error',
                'message': f'PUT CALL Invalid subRoute: {subRoute}',
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as err:
            self.log.error(f'Dashboard PUT error: {str(err)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again (dashboard controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, subRoute=None):
        """
        Handle PATCH requests for dashboard partial updates
        Currently reserved for future use
        """
        try:
            payload = request.data
            
            self.log.warning(f'PATCH request to subRoute: {subRoute}')
            return Response({
                'status': 'error',
                'message': f'PATCH CALL Invalid subRoute: {subRoute}',
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as err:
            self.log.error(f'Dashboard PATCH error: {str(err)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again (dashboard controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, subRoute=None):
        """
        Handle DELETE requests for dashboard
        Currently reserved for future use
        """
        try:
            payload = request.data
            
            self.log.warning(f'DELETE request to subRoute: {subRoute}')
            return Response({
                'status': 'error',
                'message': f'DELETE CALL Invalid subRoute: {subRoute}',
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as err:
            self.log.error(f'Dashboard DELETE error: {str(err)}', exc_info=True)
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again (dashboard controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)    
    
    
    