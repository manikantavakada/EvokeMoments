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
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        
        pageData = {
            'page_link': 'dashboard',
            'sub_link': 'dashboard',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data  # ← Pass the FULL dict here
        }

        return sendResponseScreen(request, subdomain, 'tenant/dashboard.html', pageData)
    
    
    
     
class dashboardAPIViewController(APIView):
    def __init__(self):
        self.service = dashboardServices()
        self.utility = Utility()
        self.log =logging.getLogger(__name__)
        
    def get(self, request, api_version=None , subRoute=None, subdomain =None):
        try:
            if subRoute =='get-dashboard-counts':
                from_date = request.query_params.get('from_date', None)
                to_date = request.query_params.get('to_date', None)
                
                return self.service.get_dashboard_counts(request, from_date, to_date)
            
            else:
                return Response({
                    'status': 'error',
                    'message': f'GET CALL Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request, subRoute):
        try:
            payload = request.data
            pass
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
    
    def put(self, request, subRoute):
        try:
            pass
            # payload = request.data
            # if subRoute =='add_tanent_user':
            #     return self.service.update_tenant_user(request)
            # else:
            #     return Response({
            #         'status': 'error',
            #         'message': f'Invalid subRoute: {subRoute}',
            #     }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
            
    def patch(self, request, subRoute):
        try:
            pass
            # payload = request.data
            
            # if subRoute =='change_tanent_user':
                
            #     deleted_by_user = request.user
            
            #     if not deleted_by_user.is_authenticated:
            #         return Response({
            #             'status': 'error',
            #             'message': 'Authentication required to delete user.'
            #         }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
            #     return self.service.delete_tenant_user(request, deleted_by_user)
            
            # elif subRoute =='reset_password':
            #     deleted_by_user = request.user
            
            #     if not deleted_by_user.is_authenticated:
            #         return Response({
            #             'status': 'error',
            #             'message': 'Authentication required to delete user.'
            #         }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
            #     return self.service.change_password(request)
                
            # else:
            #     return Response({
            #         'status': 'error',
            #         'message': f'Invalid subRoute: {subRoute}',
            #     }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
            
    def delete(self, request, subRoute):
        try:
            pass
            # payload = request.data
            
            # if subRoute =='delete_tanent_user':
                
            #     deleted_by_user = request.user
            
            #     if not deleted_by_user.is_authenticated:
            #         return Response({
            #             'status': 'error',
            #             'message': 'Authentication required to delete user.'
            #         }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
            #     return self.service.delete_tenant_user(request, deleted_by_user)
            # else:
            #     return Response({
            #         'status': 'error',
            #         'message': f'Invalid subRoute: {subRoute}',
            #     }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    