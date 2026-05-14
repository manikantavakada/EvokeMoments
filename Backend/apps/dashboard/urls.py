from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('<str:subRoute>/', dashboardAPIViewController.as_view(), name='dashboard_api_root'),
    path('mainadmin/<str:subRoute>/', dashboardAPIViewController.as_view(), name='clientdashboard'),
    path('clientdashboard/<str:subRoute>/', dashboardAPIViewController.as_view(), name='clientdashboard'),
]