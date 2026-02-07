from django.urls import path
from .views import *

urlpatterns = [
    path('generate_requirement/',GenerateRequirementView.as_view(),name='GenerateRequiremntPage'),
    path('requirement_report/',RequirementReportView.as_view(),name="RequirementReportPage"),
]