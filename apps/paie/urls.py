from django.urls import path
from . import views
from .vacataires import (
    VacatairesDashboardView, ReleverHeuresView,
    ValiderReleverView, EtatPaiementVacatairesView,
)

app_name = 'paie'

urlpatterns = [
    path('',               views.PaieDashboardView.as_view(),       name='dashboard'),
    path('generer/',       views.GenerationBulletinsView.as_view(),  name='generer'),
    path('valider-masse/', views.ValiderBulletinsMoisView.as_view(), name='valider_masse'),
    path('bulletins/',              views.BulletinListView.as_view(),   name='liste_bulletins'),
    path('bulletins/<int:pk>/',     views.BulletinDetailView.as_view(), name='bulletin_detail'),
    path('rubriques/',              views.RubriqueListView.as_view(),   name='rubriques'),
    path('rubriques/ajouter/',      views.RubriqueCreateView.as_view(), name='rubrique_ajouter'),
    path('virements/',              views.VirementListView.as_view(),   name='virements'),
    path('virements/nouveau/',      views.VirementCreateView.as_view(), name='virement_creer'),

    # ── Vacataires ────────────────────────────────────────────
    path('vacataires/',
         VacatairesDashboardView.as_view(),
         name='vacataires_dashboard'),

    path('vacataires/<int:enseignant_pk>/releve/<int:mois>/<int:annee>/',
         ReleverHeuresView.as_view(),
         name='vacataire_releve'),

    path('vacataires/valider/<int:releve_pk>/',
         ValiderReleverView.as_view(),
         name='vacataire_valider'),

    path('vacataires/etat/<int:mois>/<int:annee>/',
         EtatPaiementVacatairesView.as_view(),
         name='vacataires_etat'),
]
