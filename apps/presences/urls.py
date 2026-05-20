# ============================================================
#  apps/presences/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'presences'

urlpatterns = [

    # Tableau de bord (page d'accueil du module)
    # URL : /presences/
    path('', views.PresencesDashboardView.as_view(), name='dashboard'),

    # ── Feuilles de présence ──────────────────────────────────

    # Liste de toutes les feuilles
    # URL : /presences/feuilles/
    path('feuilles/', views.FeuilleListView.as_view(), name='liste'),

    # Créer une nouvelle feuille
    # URL : /presences/feuilles/nouvelle/
    path('feuilles/nouvelle/', views.FeuillePresenceCreateView.as_view(), name='nouvelle'),

    # Détail d'une feuille (résumé)
    # URL : /presences/feuilles/42/
    path('feuilles/<int:pk>/', views.FeuilleDetailView.as_view(), name='detail'),

    # ── Pointage ──────────────────────────────────────────────

    # Page de pointage (le cœur du module)
    # URL : /presences/feuilles/42/pointer/
    path('feuilles/<int:pk>/pointer/', views.PointageView.as_view(), name='pointage'),

    # ── Rapport ───────────────────────────────────────────────

    # Rapport d'absentéisme
    # URL : /presences/rapport/
    path('rapport/', views.RapportAbsentéismeView.as_view(), name='rapport'),

    # ── Justifications ────────────────────────────────────────

    # Liste des justifications
    # URL : /presences/justifications/
    path('justifications/', views.JustificationListView.as_view(), name='justifications'),

    # Soumettre une justification pour une ligne d'absence
    # URL : /presences/justifications/ligne/7/
    path('justifications/ligne/<int:ligne_pk>/', views.JustificationCreateView.as_view(), name='justifier'),

    # Traiter une justification (accepter/refuser)
    # URL : /presences/justifications/3/traiter/
    path('justifications/<int:pk>/traiter/', views.JustificationTraiterView.as_view(), name='traiter'),
]
