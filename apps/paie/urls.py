# ============================================================
#  apps/paie/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'paie'

urlpatterns = [

    # Tableau de bord
    path('', views.PaieDashboardView.as_view(), name='dashboard'),

    # ── Génération ────────────────────────────────────────────
    path('generer/',        views.GenerationBulletinsView.as_view(), name='generer'),
    path('valider-masse/',  views.ValiderBulletinsMoisView.as_view(), name='valider_masse'),

    # ── Bulletins ─────────────────────────────────────────────
    path('bulletins/',             views.BulletinListView.as_view(),   name='liste_bulletins'),
    path('bulletins/<int:pk>/',    views.BulletinDetailView.as_view(), name='bulletin_detail'),

    # ── Rubriques ─────────────────────────────────────────────
    path('rubriques/',         views.RubriqueListView.as_view(),   name='rubriques'),
    path('rubriques/ajouter/', views.RubriqueCreateView.as_view(), name='rubrique_ajouter'),

    # ── Virements ─────────────────────────────────────────────
    path('virements/',         views.VirementListView.as_view(),   name='virements'),
    path('virements/nouveau/', views.VirementCreateView.as_view(), name='virement_creer'),
]
