# ============================================================
#  apps/notes/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'notes'

urlpatterns = [

    # Tableau de bord
    path('', views.NotesDashboardView.as_view(), name='dashboard'),

    # ── Saisie des notes ──────────────────────────────────────

    # Étape 1 : Choisir classe / matière / période
    path('saisie/filtre/', views.SaisieNotesFiltreView.as_view(), name='filtre_saisie'),

    # Étape 2 : Saisir les notes élève par élève
    path('saisie/', views.SaisieNotesView.as_view(), name='saisie_notes'),

    # Relevé de notes d'une classe (tableau)
    path('releve/<int:classe_pk>/', views.ReleveClasseView.as_view(), name='releve_classe'),

    # ── Bulletins ─────────────────────────────────────────────

    # Générer les bulletins d'une classe
    path('bulletins/<int:classe_pk>/generer/', views.GenererBulletinsView.as_view(), name='generer_bulletins'),

    # Liste des bulletins (classe + période)
    path('bulletins/<int:classe_pk>/<int:periode_pk>/', views.ListeBulletinsView.as_view(), name='liste_bulletins'),

    # Détail d'un bulletin
    path('bulletins/detail/<int:pk>/', views.BulletinDetailView.as_view(), name='bulletin_detail'),

    # ── Périodes ──────────────────────────────────────────────

    path('periodes/',         views.PeriodeListView.as_view(),   name='periodes'),
    path('periodes/ajouter/', views.PeriodeCreateView.as_view(), name='periode_ajouter'),
]
