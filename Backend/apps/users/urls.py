from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('users/', views.UsersView.as_view(), name='users'),
    path('adminusers/<str:subRoute>/', UsersAPIViewController.as_view(), name='users'),
    path('dashboard/<str:subRoute>/', dashboardAPIViewController.as_view(), name='admin_dashboard'),
    
     path('firebase/<str:subRoute>/', firebaseAPIViewController.as_view(), name='firebase'),
]