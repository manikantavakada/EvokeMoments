import logging
from django.db.models import Q
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.utility.utility import Utility
from .services import *
from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from apps.utility.utility import sendResponseScreen
from apps.console.services import *

# Create your views here.
class UsersView(LoginRequiredMixin, View):
    
    login_url = '/clientadmin/'
    
    def get(self, request, subdomain=None):
        
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        
        adminPreferencesList = Utility().get_admin_sidemenu_items_list()
        
        pageData = {
            'page_link': 'security',
            'sub_link': 'users',
            'admin_console': 'MAIN_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'adminPreferencesList':adminPreferencesList
        }

        return sendResponseScreen(request, subdomain, 'mainadmin/users.html', pageData)

class UsersAPIViewController(APIView):
    def __init__(self):
        self.service = UserServices()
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
            if subRoute =='main-admin-users':
                return self.service.admin_users_table_data(request)
            
            elif subRoute =='add_admin_user':
                return self.service.add_admin_user(request)
            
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
            if subRoute =='add_admin_user':
                return self.service.update_admin_user(request)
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
                  
class dashboardAPIViewController(APIView):
    def __init__(self):
        self.service = UserServices()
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


class firebaseAPIViewController(APIView):
    
    def __init__(self, **kwargs):
        self.service = FirebaseServices()
        self.utility = Utility()
        self.log = logging.getLogger(__name__)
    
    def get(self, request, subRoute=None):
        """Handle GET requests"""
        try:
            if subRoute == 'get-tokens':
                return self.service.get_fcm_tokens(request)
            
            elif subRoute == 'notification-history':
                return self.service.get_notification_history(request)
            
            else:
                return Response({
                    'status': 'error',
                    'message': f'GET Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as err:
            self.log.error(f"Error in firebase GET: {str(err)}")
            return Response({
                'status': 'error',
                'message': 'Unable to process the request, please try again.',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request, subRoute=None):
        """Handle POST requests"""
        try:
            if subRoute == 'register-token':
                return self.service.register_fcm_token(request)
            
            elif subRoute == 'unregister-token':
                return self.service.unregister_fcm_token(request)
            
            elif subRoute == 'mark-as-read':
                return self.service.mark_notification_as_read(request)
            
            elif subRoute == 'test-notification':
                return self.service.test_notification(request)
            
            else:
                return Response({
                    'status': 'error',
                    'message': f'POST Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as err:
            self.log.error(f"Error in firebase POST: {str(err)}")
            return Response({
                'status': 'error',
                'message': 'Unable to process the request, please try again.',
                'devMsg': str(err)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
