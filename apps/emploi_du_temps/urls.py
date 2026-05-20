# ============================================================
#  apps/emploi_du_temps/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'emploi_du_temps'

urlpatterns = [

    # Grille principale de l'emploi du temps
    # URL : /emploi-du-temps/
    path('', views.EmploiDuTempsView.as_view(), name='grille'),

    # ── Créneaux ──────────────────────────────────────────────
    path('creneaux/ajouter/',          views.CreneauCreateView.as_view(), name='creneau_ajouter'),
    path('creneaux/<int:pk>/modifier/', views.CreneauUpdateView.as_view(), name='creneau_modifier'),
    path('creneaux/<int:pk>/supprimer/',views.CreneauDeleteView.as_view(), name='creneau_supprimer'),

    # ── Matières ──────────────────────────────────────────────
    path('matieres/',         views.MatiereListView.as_view(),   name='matieres'),
    path('matieres/ajouter/', views.MatiereCreateView.as_view(), name='matiere_ajouter'),

    # ── Salles ────────────────────────────────────────────────
    path('salles/',         views.SalleListView.as_view(),   name='salles'),
    path('salles/ajouter/', views.SalleCreateView.as_view(), name='salle_ajouter'),

    # ── Créneaux horaires ──────────────────────────────────────
    path('horaires/',         views.CreneauHoraireListView.as_view(),   name='horaires'),
    path('horaires/ajouter/', views.CreneauHoraireCreateView.as_view(), name='horaire_ajouter'),

    # ── API JSON ───────────────────────────────────────────────
    path('api/', views.EmploiDuTempsAPIView.as_view(), name='api'),
]
