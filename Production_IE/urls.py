from django.urls import path
from .views import *

urlpatterns=[
    path("stylecost/",StyleCostCMTView.as_view(), name="StyleCostCMTPage"),
    path("stylecost-report/",StyleCostReportView.as_view(), name="StyleCostReportPage"),
    path('ppm_entry/',PPMEntryView.as_view(),name="PPMEntryPage"),
    path('ppm_answer/',PPMAnswerView.as_view(),name='PPMAnswerPage'),
    path('ppm_report/',PPMReportView.as_view(),name='PPMReportPage'),
    path('vendor_issue/',ProductionIssueView.as_view(),name="ProductionIssuePage"),
    path('production_issue_report/',ProductionIssueReportView.as_view(),name="ProductionIssueReportPage"),
    path('production_receive/',ProductionRcvSZView.as_view(),name="ProductionRcvPage"),
    path('production_rcv_report/',ProductionRcvReportView.as_view(),name="ProductionRcvReportPage"),
    path('production_vendor_tally/',ProductionVendorTallyView.as_view(),name="ProductionVendorTallyPage")
]