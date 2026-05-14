from django.urls import path
from .import views
from .views import *

urlpatterns = [
    
    path('event/google-login/', GoogleLoginView.as_view(), name='google_login'),
    path('event/google-callback/', GoogleCallbackView.as_view(), name='google_callback'),
    
    path('outlook/login/', OutlookLoginView.as_view(), name='outlook_login'),
    path('outlook/callback/', OutlookCallbackView.as_view(), name='outlook_callback'),
    
    # END USERS REGISTRATION & AUTH - SPECIFIC PATHS FIRST
    path('login/', EventLoginView.as_view(), name='login'),
    path('registeredusers/', views.EventRegisteredUsersView.as_view(), name='registeredusers'),
    path('event/event-user-registration/', EndUserRegisterView.as_view(), name='enduser-register'),
    path('event/event-user-login/', EndUserLoginView.as_view(), name='enduser-login'),
    path('event/event-user-profile/', EndUserProfileView.as_view(), name='enduser-profile'),
    path('event/enduserlogout/', EndUserLogoutView.as_view(), name='enduser-logout'),
    path('event/password-reset-request/', PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('event/password-reset-confirm/<uuid:token>/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),

    # OTHER SPECIFIC PATHS
    path('events/', events, name='events'),
    path('photos/', photos, name='photos'),
    path('photo_categories/', photos_categories, name='photo_categories'),
    path('updateProfile/', updateProfile, name='updateprofile'),
    path('about/', about, name='about'),
    path('photos_pending/', photos_pending, name='photos_pending'),
    path('attendedevents/', attendee_events, name='attendee_events'),
    path('attendeedevents/<int:event_id>/', attendee_event_photos, name='attendee_event_photos'),

    # CATCH-ALL PATTERNS LAST
    path('events/<str:subRoute>/', EventsAPIViewController.as_view(), name='events'),
    path('registeredeventusers/<str:subRoute>/', EventsRegisteredUsersAPIViewController.as_view(), name='registeredusers'),
    path('searchUserPhotos/<int:event_id>/', SearchUserPhotosAPIView.as_view(), name='search-user-photos'),
    path('adminevents/<str:subRoute>/', EventsAdminAPIViewController.as_view(), name='events'),
    path('commonPhotos/<int:event_id>/', CommonPhotosListAPIView.as_view(), name='common-photos'),
    path('photoshare/<str:photo_id>/', EventsPhotoShareView.as_view(), name='photoshare'),
    path('bulk-download/', BulkPhotoSignedURLView.as_view(), name='bulk-photo-signed-download'),
    path('qrposter/<str:subRoute>/', QRApiGenerate.as_view(), name='qrposter'),
    path('stream-download/<str:photo_id>/', SingleStreamDownloadView.as_view(), name='stream_download'),
    path('bulk-stream-download/', BulkStreamDownloadView.as_view(), name='bulk_stream_download'),
]


    
