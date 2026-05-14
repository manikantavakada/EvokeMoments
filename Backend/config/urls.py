"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# config/urls.py
from django.contrib import admin
from django.urls import path,include
from django.shortcuts import redirect
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from apps.events.views import EventLoginView
from django.conf import settings

from django.conf.urls.static import static
from public.views import centralLoginAPIViewController, render_react_console
from public.views import firebase_messaging_sw

urlpatterns = [
    path('admin/', admin.site.urls),
    path("firebase-messaging-sw.js", firebase_messaging_sw, name="firebase-sw"),
    # path('admin/', CustomPublicLoginView.as_view(), name='mainadmin_login'),
    path('clientadmin/', lambda request: render_react_console(request, 'client'), name='tenant_login'),
    path('clientadmin/dashboard/', lambda request: render_react_console(request, 'client'), name='tenant_dashboard'),
    path('clientadmin/events/', lambda request: render_react_console(request, 'client'), name='tenant_events_react'),
    path('clientadmin/photos/', lambda request: render_react_console(request, 'client'), name='tenant_photos_react'),
    path('clientadmin/registeredusers/', lambda request: render_react_console(request, 'client'), name='tenant_registered_users_react'),
    path('clientadmin/users/', lambda request: render_react_console(request, 'client'), name='tenant_users_react'),
    path('clientadmin/subscriptions/', lambda request: render_react_console(request, 'client'), name='tenant_subscriptions_react'),
    path('clientadmin/notifications/', lambda request: render_react_console(request, 'client'), name='tenant_notifications_react'),
    path('clientadmin/photo_categories/', lambda request: render_react_console(request, 'client'), name='tenant_photo_categories_react'),
    
    path('api/v1/clientadmin/<str:subRoute>/', centralLoginAPIViewController.as_view(), name='clientadmin_api'),
    path('api/v1/backendadmin/<str:subRoute>/', centralLoginAPIViewController.as_view(), name='backendadmin_api'),
    
    # SECURITY
    path('clientadmin/',include('apps.security.urls'),name='security'),
    path('api/v1/',include('apps.security.urls'),name='security'),
    
    # USERS
    path('clientadmin/',include('apps.users.urls'),name='users'),
    path('api/v1/',include('apps.users.urls'),name='users'),
    
    # EVENTS
    # path('clientadmin/',include('apps.events.urls'),name='events'),
    # path('api/v1/',include('apps.events.urls'),name='events'),
    path('', lambda r: redirect('tenant_dashboard')),  # Optional: root → dashboard
    path('logout/', auth_views.LogoutView.as_view(next_page='https://evomomentsframe.in/mainadmin/'), name='logout'),
    
    # EVENT USERS
    path('clientadmin/', include('apps.events.urls'),name='events'),
    
    path('eventuser/', include('apps.events.urls'),name='events'),
    path('api/v1/',include('apps.events.urls'),name='events'),
    
    path('clientadmin/', include(('apps.notifications.urls', 'notifications'), namespace='client_notifications')),
    path('api/v1/', include(('apps.notifications.urls', 'notifications'), namespace='api_notifications')),
    
    path('api/v1/', include('apps.tenants.urls')),
        
    # DASHBOARD
    path('api/v1/',include('apps.dashboard.urls'),name='dashboard'),
    path('api/v1/clientadmin/<str:subRoute>/', centralLoginAPIViewController.as_view(), name='get_user_details'),  # ← named
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
