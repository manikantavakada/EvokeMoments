from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('subscriptions/', views.clientSubscriptionsView.as_view(), name='subscriptions'),
    path('users/', views.tanentUsersView.as_view(), name='users'),
    path('users/<str:subRoute>/', tanentUsersAPIViewController.as_view(), name='users'),
    path('subscriptions/<str:subRoute>/', tanentSubscriptionAPIViewController.as_view(), name='subscriptions_routes'),


]