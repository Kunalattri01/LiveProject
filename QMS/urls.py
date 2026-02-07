from django.urls import path
from .views import *

urlpatterns = [
    path('external_audit/',ExternalAuditView.as_view(),name="ExternalAuditPage"),
    path('audit_report/',AuditReportView.as_view(),name="AuditReportPage"),
]