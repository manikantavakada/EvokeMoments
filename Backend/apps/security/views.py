import logging
from django.db.models import Q
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.utility.utility import Utility
from .services import *
from django.shortcuts import render
from apps.tenantsidemenu.services import *
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from apps.utility.utility import sendResponseScreen
from django.db import connection
        


class clientSubscriptionsView(LoginRequiredMixin, View):
    login_url = settings.LOGIN_URL
    
    def get(self, request, subdomain=None):
        tenant = connection.tenant
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
        
        pageData = {
            'page_link': 'subscriptions',
            'sub_link': 'subscriptions',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data,  # ← Pass the FULL dict here
            'tenant_logo':tenant_logo,
            'current_user_email': request.user.email,
            'appVersion':'1.0.0'
        }

        return sendResponseScreen(request, subdomain, 'tenant/subscriptions.html', pageData)
    

# Create your views here.
class tanentUsersView(LoginRequiredMixin, View):
    
    login_url = '/clientadmin/'
    
    def get(self, request, subdomain=None):
        tenant = connection.tenant
        service = SideMenuService()
        menu_data = service.get_current_menu(request)  # This is dict with 'menuList' and 'hasPermissionForCurrPage'
        adminPreferencesList = Utility().get_sidemenu_items_list()
        
        tenant_logo = request.build_absolute_uri(tenant.logo.url) if tenant.logo else None
        pageData = {
            'page_link': 'security',
            'sub_link': 'users',
            'admin_console': 'CLIENT_ADMIN',
            'currentMenu': menu_data, # ← Pass the FULL dict here
            "adminPreferencesList":adminPreferencesList,
            'tenant_logo':tenant_logo,
            'current_user_email': request.user.email,
            'appVersion':'1.0.0'
        }

        return sendResponseScreen(request, subdomain, 'tenant/users.html', pageData)
    
class tanentUsersAPIViewController(APIView):
    def __init__(self):
        self.service = tanentUserServices()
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
            payload = request.data
            if subRoute =='users-table-data':
                return self.service.users_table_data(request)
            
            elif subRoute =='all_users-table-data':
                return self.service.all_users_table_data(request)
            
            elif subRoute =='add_tanent_user':
                return self.service.add_tenant_user(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
            
    def put(self, request, subRoute):
        try:
            payload = request.data
            
            if subRoute =='add_tanent_user':
                return self.service.update_tenant_user(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
              
    def patch(self, request, subRoute):
        try:
            payload = request.data
            
            if subRoute =='change_tanent_user':
                
                deleted_by_user = request.user
            
                if not deleted_by_user.is_authenticated:
                    return Response({
                        'status': 'error',
                        'message': 'Authentication required to delete user.'
                    }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
                return self.service.delete_tenant_user(request, deleted_by_user)
            
            elif subRoute =='reset_password':
                deleted_by_user = request.user
            
                if not deleted_by_user.is_authenticated:
                    return Response({
                        'status': 'error',
                        'message': 'Authentication required to delete user.'
                    }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
                return self.service.change_password(request)
                
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
                 
    def delete(self, request, subRoute):
        try:
            payload = request.data
            
            if subRoute =='delete_tanent_user':
                
                deleted_by_user = request.user
            
                if not deleted_by_user.is_authenticated:
                    return Response({
                        'status': 'error',
                        'message': 'Authentication required to delete user.'
                    }, status=status.HTTP_401_UNAUTHORIZED)
                    
                    
                return self.service.delete_tenant_user(request, deleted_by_user)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)


class tanentSubscriptionAPIViewController(APIView):
    
    def __init__(self):
        self.service = tanentSubscriptionServices()
        self.utility = Utility()
        self.log =logging.getLogger(__name__)
        
    def get(self, request, api_version=None , subRoute=None, subdomain =None):
        try:
            pass

        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent subscription controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def post(self, request, subRoute):
        try:
            payload = request.data
            if subRoute =='tenant-subscription-tabledata':
                return self.service.subscriptions_tabledata(request)
            else:
                return Response({
                    'status': 'error',
                    'message': f'Invalid subRoute: {subRoute}',
                }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            return Response({
                'status': 'error',
                'message': 'Unable to process the request please try again(tanent user controller).',
                'devMsg': str(err)
            }, status=status.HTTP_400_BAD_REQUEST)