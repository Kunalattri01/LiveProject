from django.urls import path
from .views import *

urlpatterns = [
    path('sales_entry/',SalesEntryView.as_view(),name="SalesEntryPage"),
    path('forward_booking/',ForwardBookingView.as_view(),name="ForwardBookingPage"),
]