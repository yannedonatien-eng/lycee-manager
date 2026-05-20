# ============================================================
#  apps/discipline/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'discipline'

urlpatterns = [
    path('',                                    views.DisciplineDashboardView.as_view(), name='dashboard'),
    path('incidents/',                          views.IncidentListView.as_view(),        name='incidents'),
    path('incidents/signaler/',                 views.IncidentCreateView.as_view(),      name='incident_signaler'),
    path('incidents/<int:pk>/',                 views.IncidentDetailView.as_view(),      name='incident_detail'),
    path('incidents/<int:incident_pk>/sanctionner/', views.SanctionCreateView.as_view(), name='sanctionner'),
    path('incidents/<int:incident_pk>/convoquer/',   views.ConvocationCreateView.as_view(), name='convoquer'),
    path('eleves/<int:eleve_pk>/fiche/',        views.FicheEleveView.as_view(),          name='fiche_eleve'),
]
