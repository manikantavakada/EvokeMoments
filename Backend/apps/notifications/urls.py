from django.urls import path
from .import views
from .views import (
    NotificationListView,
    NotificationDetailView,
    NotificationStatsView,
    NotificationMarkAllReadView,
    NotificationPreferenceView,
    NotificationViewController
)

app_name = 'notifications'

urlpatterns = [
    # Notification CRUD
    path('notifications/', views.NotificationsView.as_view(), name='notifications_page'),
    
    path('get-notifications-list', NotificationListView.as_view(), name='list'),
    path('get-notifications/<int:notif_id>/', NotificationDetailView.as_view(), name='detail'),
    
    # Bulk operations
    path('mark-all-read/', NotificationMarkAllReadView.as_view(), name='mark_all_read'),
    
    # Statistics
    path('stats/', NotificationStatsView.as_view(), name='stats'),
    
    # Preferences
    path('preferences/', NotificationPreferenceView.as_view(), name='preferences'),
    
    path('notifications/<str:subRoute>/', NotificationViewController.as_view(), name='notifications'),
]
