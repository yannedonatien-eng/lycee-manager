# ============================================================
#  apps/eleves/urls.py
#  Routage des URLs de l'app élèves
#
#  COMMENT FONCTIONNENT LES URLS DJANGO ?
#  ────────────────────────────────────────
#  Quand l'utilisateur visite /eleves/42/modifier/, Django :
#  1. Lit config/urls.py → trouve include('apps.eleves.urls')
#     pour le préfixe 'eleves/'
#  2. Lit ce fichier → cherche le pattern qui correspond à '42/modifier/'
#  3. Trouve path('<int:pk>/modifier/', EleveUpdateView...)
#  4. Appelle EleveUpdateView avec kwargs={'pk': 42}
#
#  Les <type:nom> dans les patterns s'appellent des "convertisseurs" :
#  • <int:pk>  → un entier obligatoire, accessible via kwargs['pk']
#  • <str:nom> → une chaîne de caractères
#  • <slug:s>  → une chaîne URL-safe (lettres, chiffres, tirets)
#
#  app_name = 'eleves' permet d'utiliser les URLs nommées :
#  reverse('eleves:liste')   → '/eleves/'
#  reverse('eleves:detail', kwargs={'pk': 42}) → '/eleves/42/'
#  Dans les templates : {% url 'eleves:detail' eleve.pk %}
# ============================================================

from django.urls import path
from . import views

# Namespace de l'application — obligatoire pour les URLs nommées
app_name = 'eleves'

urlpatterns = [

    # ──────────────────────────────────────────────────────────
    # ÉLÈVES
    # ──────────────────────────────────────────────────────────

    # Liste de tous les élèves
    # URL : /eleves/
    # Nom : eleves:liste
    path(
        '',
        views.EleveListView.as_view(),
        # ↑ .as_view() transforme la classe en fonction appelable
        #   (nécessaire pour les vues basées sur des classes)
        name='liste'
    ),

    # Ajouter un nouvel élève
    # URL : /eleves/ajouter/
    # Nom : eleves:ajouter
    path(
        'ajouter/',
        views.EleveCreateView.as_view(),
        name='ajouter'
    ),

    # Fiche détail d'un élève (42 = exemple d'identifiant)
    # URL : /eleves/42/
    # Nom : eleves:detail
    path(
        '<int:pk>/',
        views.EleveDetailView.as_view(),
        name='detail'
    ),

    # Modifier la fiche d'un élève
    # URL : /eleves/42/modifier/
    # Nom : eleves:modifier
    path(
        '<int:pk>/modifier/',
        views.EleveUpdateView.as_view(),
        name='modifier'
    ),

    # Supprimer un élève (avec confirmation)
    # URL : /eleves/42/supprimer/
    # Nom : eleves:supprimer
    path(
        '<int:pk>/supprimer/',
        views.EleveDeleteView.as_view(),
        name='supprimer'
    ),

    # Inscrire un élève dans une classe
    # URL : /eleves/42/inscrire/
    # Nom : eleves:inscrire
    path(
        '<int:pk>/inscrire/',
        views.InscrireEleveView.as_view(),
        name='inscrire'
    ),

    # Ajouter un tuteur à un élève
    # URL : /eleves/42/tuteur/ajouter/
    # Nom : eleves:ajouter_tuteur
    path(
        '<int:pk>/tuteur/ajouter/',
        views.AjouterTuteurView.as_view(),
        name='ajouter_tuteur'
    ),

    # ──────────────────────────────────────────────────────────
    # CLASSES
    # ──────────────────────────────────────────────────────────

    # Liste des classes de l'année active
    # URL : /eleves/classes/
    # Nom : eleves:classes
    path(
        'classes/',
        views.ClasseListView.as_view(),
        name='classes'
    ),

    # Détail d'une classe (liste de ses élèves)
    # URL : /eleves/classes/3/
    # Nom : eleves:classe_detail
    path(
        'classes/<int:pk>/',
        views.ClasseDetailView.as_view(),
        name='classe_detail'
    ),

    # ──────────────────────────────────────────────────────────
    # API (retourne du JSON, utilisé par JavaScript)
    # ──────────────────────────────────────────────────────────

    # Recherche rapide (AJAX) — utilisée par la barre de recherche
    # URL : /eleves/api/recherche/?q=kaboré
    # Nom : eleves:api_recherche
    path(
        'api/recherche/',
        views.EleveSearchAPIView.as_view(),
        name='api_recherche'
    ),
]
