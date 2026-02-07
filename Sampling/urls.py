from django.urls import path
from .views import *

urlpatterns = [
    path('design/',DesingView.as_view(),name="DesignPage"),
    path('designreport/',DesignReportView.as_view(),name="DesignReportPage"),
    path('designreport_new/',NewDesignReportView.as_view(),name="NewDesignReportPage"),
    path('pannel/',PannelView.as_view(),name='PannelPage'),
    path('pannel_report/',PannelReportView.as_view(),name="PannelReportPage"),
]