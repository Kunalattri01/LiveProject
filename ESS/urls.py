from django.urls import path
from .views import *

urlpatterns=[
    path("attendance-report/",AttendanceView.as_view(), name="AttendancePage"),
    path("extension_list/",PhoneExtnView.as_view(), name="ExtensionListPage"),
    path('manpower_report/',ManPowerDtlView.as_view(), name="ManPowerDtlPage"),
    path('resign_reason/',ResignReasonView.as_view(),name='ReasonResignPage'),
]