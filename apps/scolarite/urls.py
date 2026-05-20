from django.urls import path
from . import views
from .views_coris import (
    PaiementCorisFormView,
    VerifierStatutCorisView,
    WebhookCorisView,
    HistoriqueCorisView,
)
from .views_pdf import RecuPaiementView, RecuPaiementPDFView, RecusFraisView

app_name = 'scolarite'

urlpatterns = [
    path('',                                    views.ScolariteDashboardView.as_view(),   name='dashboard'),
    path('frais/',                              views.FraisListView.as_view(),            name='liste'),
    path('frais/<int:pk>/',                     views.FraisDetailView.as_view(),           name='detail'),
    path('frais/creer/<int:eleve_pk>/',         views.FraisCreateView.as_view(),           name='creer'),
    path('frais/initialiser/',                  views.InitialiserFraisView.as_view(),      name='initialiser'),
    path('frais/<int:frais_pk>/paiement/',      views.PaiementCreateView.as_view(),        name='paiement'),
    path('frais/<int:pk>/recu/',                RecusFraisView.as_view(),                  name='frais_recu'),
    path('tarifs/',                             views.TarifListView.as_view(),             name='tarifs'),
    path('tarifs/ajouter/',                     views.TarifCreateView.as_view(),           name='tarif_ajouter'),
    path('rapport/',                            views.RapportRecouvrementView.as_view(),   name='rapport'),
    path('paiements/<int:pk>/recu/',            RecuPaiementView.as_view(),                name='recu'),
    path('paiements/<int:pk>/recu/pdf/',        RecuPaiementPDFView.as_view(),             name='recu_pdf'),
    path('coris/payer/<int:frais_pk>/',         PaiementCorisFormView.as_view(),           name='coris_payer'),
    path('coris/statut/<str:transaction_id>/',  VerifierStatutCorisView.as_view(),         name='coris_statut'),
    path('coris/webhook/',                      WebhookCorisView.as_view(),                name='coris_webhook'),
    path('coris/historique/',                   HistoriqueCorisView.as_view(),             name='coris_historique'),
]
