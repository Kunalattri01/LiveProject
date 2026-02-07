from django.urls import path
from django.contrib.auth import views as auth_views
from .views import *

urlpatterns = [
    path('',LoginView.as_view(), name="LoginPage"),
    path('logout/', LogOutView.as_view(), name='logout'),
]

