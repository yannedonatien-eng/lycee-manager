# ============================================================
#  apps/personnel/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'personnel'

urlpatterns = [

    # Tableau de bord
    path('', views.PersonnelDashboardView.as_view(), name='dashboard'),

    # ── Enseignants ───────────────────────────────────────────
    path('enseignants/',                    views.EnseignantListView.as_view(),   name='enseignants'),
    path('enseignants/ajouter/',            views.EnseignantCreateView.as_view(), name='enseignant_ajouter'),
    path('enseignants/<int:pk>/',           views.EnseignantDetailView.as_view(), name='enseignant_detail'),
    path('enseignants/<int:pk>/modifier/',  views.EnseignantUpdateView.as_view(), name='enseignant_modifier'),

    # ── Personnel administratif ───────────────────────────────
    path('administratif/',         views.PersonnelAdminListView.as_view(),   name='admin_list'),
    path('administratif/ajouter/', views.PersonnelAdminCreateView.as_view(), name='admin_ajouter'),

    # ── Contrats ──────────────────────────────────────────────
    path('enseignants/<int:enseignant_pk>/contrat/ajouter/',
         views.ContratCreateView.as_view(), name='contrat_ajouter'),

    # ── Congés ────────────────────────────────────────────────
    path('enseignants/<int:enseignant_pk>/conge/ajouter/',
         views.CongeCreateView.as_view(), name='conge_ajouter'),
    path('conges/<int:pk>/traiter/',
         views.CongeTraiterView.as_view(), name='conge_traiter'),

    # ── Catégories ────────────────────────────────────────────
    path('categories/',         views.CategorieListView.as_view(),   name='categories'),
    path('categories/ajouter/', views.CategorieCreateView.as_view(), name='categorie_ajouter'),
]
