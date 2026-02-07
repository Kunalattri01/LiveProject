from django.urls import path
from django.urls import path
from .views import *

urlpatterns = [
    path("EnergyCostEntry/",EnergyCostView.as_view(),name="EnergyCostPage"),
]