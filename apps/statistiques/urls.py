# ============================================================
#  apps/statistiques/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'statistiques'

urlpatterns = [
    path('',                        views.TableauDeBordView.as_view(),       name='dashboard'),
    path('api/resultats/',          views.ResultatsParClasseAPIView.as_view(), name='api_resultats'),
    path('api/salaires/',           views.MasseSalarialeAPIView.as_view(),   name='api_salaires'),
    path('api/recouvrement/',       views.RecouvrementAPIView.as_view(),     name='api_recouvrement'),
    path('export/<str:type_export>/', views.ExportExcelView.as_view(),       name='export'),
]
