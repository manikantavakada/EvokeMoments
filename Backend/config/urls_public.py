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
"""
URLs for the 'public' schema.
"""

from django.contrib import admin
from django.urls import include, path
from public.views import centralLoginAPIViewController, render_react_console  # Adjust import path
from apps.tenants.views import tanentsAPIViewController
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from django.views.generic import TemplateView
from apps.events.views import EventLoginView
from public.views import password_reset_expired
from django.conf import settings
from django.conf.urls.static import static
from public.views import firebase_messaging_sw

urlpatterns = [
    path("admin/", admin.site.urls),
    path("firebase-messaging-sw.js", firebase_messaging_sw, name="firebase-sw"),
    path("", lambda request: render_react_console(request, "site"), name="react_site"),
    path("mainadmin/landing/", lambda request: render_react_console(request, "site"), name="react_site_landing"),
    path('mainadmin/', lambda request: render_react_console(request, 'admin'), name='mainadmin_login'),
    path('mainadmin/dashboard/', lambda request: render_react_console(request, 'admin'), name='mainadmin_dashboard'),
    path('mainadmin/accounts/', lambda request: render_react_console(request, 'admin'), name='mainadmin_accounts'),
    path('mainadmin/packages/', lambda request: render_react_console(request, 'admin'), name='mainadmin_packages'),
    path('mainadmin/signupleads/', lambda request: render_react_console(request, 'admin'), name='mainadmin_signupleads'),
    path('mainadmin/users/', lambda request: render_react_console(request, 'admin'), name='mainadmin_users'),
    
    # Backend Admin APIs
    path('api/v1/backendadmin/<str:subRoute>/', centralLoginAPIViewController.as_view(), name='backendadmin_api'),
    # Tenants API
    path('api/v1/tanents/<str:subRoute>/', tanentsAPIViewController.as_view(), name='tanents_api'),
    # Logout
    path('logout/', LogoutView.as_view(next_page='/mainadmin/'), name='logout'),
    # Password Reset APIs (django-rest-passwordreset)
    path(
        'api/v1/password_reset/',
        include('django_rest_passwordreset.urls', namespace='password_reset')
    ),
    # Password Reset UI
    path(
        'password-reset/',
        TemplateView.as_view(template_name='public/password_reset_form.html'),
        name='password_reset_form'
    ),
    # Optional: Invalid reset link page
    path(
        'password-reset/invalid/',
        TemplateView.as_view(template_name='public/password_reset_invalid.html'),
        name='password_reset_invalid'
    ),
    
    path('eventuser/login/', EventLoginView.as_view(), name='event_login_page'),
    
    # USERS URLS
    path('mainadmin/',include('apps.users.urls'),name='users'),
    path('api/v1/',include('apps.users.urls'),name='users'),
    
    path('mainadmin/', include('apps.tenants.urls'), name='tenants'),
    path('api/v1/', include('apps.tenants.urls'), name='tenants'),
    
    path('api/v1/dashboard/', include('apps.dashboard.urls'), name='main_dashboard'),
    
    # LINK EXPAIRED VIEW
    path('password-reset/expired/', password_reset_expired, name='password_reset_expired'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
