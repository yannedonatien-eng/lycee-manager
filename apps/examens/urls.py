# ============================================================
#  apps/examens/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'examens'

urlpatterns = [
    path('',                                        views.ExamensDashboardView.as_view(),  name='dashboard'),
    path('sessions/',                               views.SessionListView.as_view(),        name='sessions'),
    path('sessions/nouvelle/',                      views.SessionCreateView.as_view(),      name='session_creer'),
    path('sessions/<int:pk>/',                      views.SessionDetailView.as_view(),      name='session_detail'),
    path('sessions/<int:session_pk>/inscrire/',     views.InscrireCandidatsView.as_view(),  name='inscrire_candidats'),
    path('sessions/<int:session_pk>/resultats/',    views.SaisirResultatsView.as_view(),    name='saisir_resultats'),
    path('sessions/<int:session_pk>/convocations/', views.ConvocationsPDFView.as_view(),    name='convocations_pdf'),
]
