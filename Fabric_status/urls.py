from django.urls import path
from .views import *

urlpatterns = [
    path("bulk_po_detail/",BulkPoDetailView.as_view(),name="BulkPoDetail"),
    path("stylewise_fab_status/",StyleWiseFabricStatusView.as_view(),name="Stylewise_Fab_Status_Page"),
    path('bulk_allocation/',BulkAllocationView.as_view(), name='RawBulkAllocationPage'),
    path('bulk_allocation_report/',BulkAllocationReportView.as_view(), name="BulkAllocationReportPage"),
    path('apps_itemcode/',AppsItemCodeView.as_view(), name="AppsItemCodePage"),
    path('po_details/',PODetailsView.as_view(), name="PODetailsPage"),
    path('style_fab_dtls/',StyleWiseFabDtlsView.as_view(), name="StyleWiseFabDtlsPage"),
    path('excel/',TestView.as_view(), name="StyleStatusExcel"),
]