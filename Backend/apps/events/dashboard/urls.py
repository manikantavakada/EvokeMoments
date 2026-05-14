from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('mainadmin/<str:subRoute>/', dashboardAPIViewController.as_view(), name='clientdashboard'),
    path('clientdashboard/<str:subRoute>/', dashboardAPIViewController.as_view(), name='clientdashboard'),
]