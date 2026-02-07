from django.urls import path
from .views import *

urlpatterns=[
    path('confirmOrder/',ConfirmOrderView.as_view(),name="ConfirmOrderPage"),
    path('fabricprice/',FabricPriceView.as_view(),name="FabricPricePage"),
    path('dyeingprinting/',DyeingPrintingView.as_view(),name="DyeingPrintingPage"),
    path('salesturnover/',SalesTurnOverView.as_view(),name="SalesTurnOverPage"),
    path('permissions_report/',PermissionReportView.as_view(),name="PermissionReportPage"),
    path('order_delivery/',OrderDeliveryView.as_view(),name="OrderDeliveryPage"),
    path('order_delivery_new/',OrderDeliveryNewView.as_view(),name="OrderDeliveryNewPage"),
    path('fabric_status/',FabricStatusView.as_view(),name="FabricStatusPage"),
    path('meeting_calendar/',MeetingCalendarView.as_view(),name="MeetingCalendarPage"),
    path('main_report/',MainReportView.as_view(),name="MainReportPage"),
    path('sampling_summary/',SamplingSummaryView.as_view(),name="SamplingSummaryPage"),
]