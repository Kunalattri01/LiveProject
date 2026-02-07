from django.urls import path
from .views import *

urlpatterns = [
    path('fabric_approval/',FabricApprovalView.as_view(),name="FabricApprovalPage"),
    path('fabric_tna/',FabricTnaView.as_view(),name="FabricTNAPage"),
    path('greige_fabric_tna/',GreigeFabricTnaView.as_view(),name="GreigeFabricTNAPage"),
    path('fit_tna/',FitTnaView.as_view(),name="FitTNAPage"),
    path('tna_summary/',TnaSummaryView.as_view(),name="TnaSummaryPage"),
    path('production_tna/',ProductionTnaView.as_view(),name="ProductionTNAPage"),
    path('production_pva/',ProductionPvaView.as_view(),name="ProductionPvaPage"),
    path('fabric_plan_vs_actual/',FabricPlanVsActualView.as_view(),name="FabricPlanVsActualPage"),
    path('internal_cp/',InternalCPView.as_view(),name='InternalCPPage'),
    path('internal_cp_report/',InternalCpReportView.as_view(),name='InternalCpReportPage'),
    path('fit_tna_graph/',FitTNAGRAPHView.as_view(),name="FitTNAGraphPage"),
    path('dpr_report/',DprReportView.as_view(),name="DprReportPage"),
    path('size_rnd_dates/',SizeSetRndView.as_view(),name="SizeRndPage"),
    path('trims_tna/',TrimsTNAView.as_view(),name="TrimsTNAPage"),
    path('trims_tna_pva/',TrimsTNAPVAView.as_view(),name="TrimsTNAPVAPage"),
    path('emb_fabric_tna/', EMBTnaView.as_view(), name="EMBTNAPage"),
    path('emb_pva/',EmbPVAView.as_view(), name="EmbPVAPage"),
    path('import_approvals/',InternalCPImportView.as_view(),name='InternalCPImportPage'),
    path('internal_cp_nlr/',InternalCPNLRView.as_view(),name='InternalCPNLRPage'), #ms
    # path('internal_cp_report_nlr/',InternalCpReportNLRView.as_view(),name='InternalCpReportNLRPage'),
]