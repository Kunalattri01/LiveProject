from django.urls import path
from .views import *

urlpatterns=[
    path("orderdetails/",OrderdetailsView.as_view(), name="OrderDetailsPage"),
    path("cbr-report/",CbrReportView.as_view(), name="CbrReportPage"),
    path("bom-handover-status/",BomHandoverView.as_view(),name="BOMHandoverPage"),
    path('sample-inquiry/',SampleInquiryView.as_view(),name="SampleInquiryPage"),
    path('sample-inquiry-report/',SampleInquiryReportView.as_view(),name="SampleInquiryReportPage"),
    path('samping_request/',SamplingRequestView.as_view(),name='SamplingRequestPage'),
    path('trims_po_approval/',TrimsPOs.as_view(),name='TrimsPOApproval'),
    path('costing_form/',CostingFormView.as_view(),name='CostingFormPage'),
]