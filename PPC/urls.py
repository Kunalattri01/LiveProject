from django.urls import path
from .views import *

urlpatterns = [
    path('planning/',PlanningView.as_view(),name="PlanningPage")
]