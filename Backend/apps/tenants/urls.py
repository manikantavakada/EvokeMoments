from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('packages/', views.PackageView.as_view(), name='users'),
    path('signupleads/', views.TenantSignUpLeadsView.as_view(), name='signupleads'),
    path('packages/<str:subRoute>/', packageAPIViewController.as_view(), name='packages'),
    path('frontendpackages/<str:subRoute>/', frontEndpackageAPIViewController.as_view(), name='frontend_packages'),
    path('landing/', landing, name='landing'),
    path('email-verify/', email_verify, name='email_verify'),
    path('package-selection/', package_selection, name='package_selection'),
    path('signup/', signup, name='signup'),
    path('payment-gateway/', payment_gateway, name='payment_gateway'),
    path('payment-process/', payment_process, name='payment_process'),
    path('success/', sucess, name='sucess'),
    path('tenant/updateLogo/', UpdateTenantLogoView.as_view(), name='update_tenant_logo'),
    
    path('payment/<str:subRoute>/', PaymentAPIViewController.as_view(), name='payment_controller'),
]