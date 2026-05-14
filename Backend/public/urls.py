from django.urls import path
from .import views
from .views import *

urlpatterns = [
    path('mainadmin/<str:subRoute>/', centralLoginAPIViewController.as_view(), name='mainadmin'),
]
