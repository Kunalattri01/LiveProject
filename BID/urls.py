from django.urls import path
from .views import *

urlpatterns = [
    path('bid_entry/',BidTrimsView.as_view(),name="BidTrimsPage"),
    path('vendor_entry/',VendorEntryView.as_view(),name='VendorEntryPage'),
    path('bid_report/',BidReportView.as_view(),name='BidReportPage'),
]