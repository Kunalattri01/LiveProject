from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('',include('UserInterface.urls')),
    path('master/',include("Master.urls")),
    path("merchant/",include("Merchant.urls")),
    path("Dashboard/",include("Dashboard.urls")),
    path("maintenance/",include("Maintenance.urls")),
    path('production/',include("Production_IE.urls")),
    path('management/',include("Management.urls")),
    path('ppc/',include('PPC.urls')),
    path('tna/',include("TNA.urls")),
    path('sampling/',include('Sampling.urls')),
    path('shipping/',include("Shipping.urls")),
    path('fabric_status/',include("Fabric_status.urls")),
    path('QMS/',include('QMS.urls')),
    path('ESS/',include('ESS.urls')),
    path('bid/',include('BID.urls')),
    path('requirement/',include('Requirements.urls')),
]
# + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)


#  side meny bkack m bhut ajjeb lg rha h color light krde uska ok 
# close nhi hota kya menu 
# close ka option de tbhi thik lgega
# or kuch ho toh bta? ye picture wale error mujhe pata h upper wale batao
