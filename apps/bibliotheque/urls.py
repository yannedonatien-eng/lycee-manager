# ============================================================
#  apps/bibliotheque/urls.py
# ============================================================

from django.urls import path
from . import views

app_name = 'bibliotheque'

urlpatterns = [
    path('',                        views.BibliothequeView.as_view(),    name='accueil'),
    path('ouvrages/',               views.OuvrageListView.as_view(),     name='ouvrages'),
    path('ouvrages/ajouter/',       views.OuvrageCreateView.as_view(),   name='ouvrage_ajouter'),
    path('prets/',                  views.PretListView.as_view(),        name='prets'),
    path('prets/nouveau/',          views.PretCreateView.as_view(),      name='pret_creer'),
    path('prets/<int:pk>/rendre/',  views.RendreOuvrageView.as_view(),   name='pret_rendre'),
    path('documents/',              views.DocumentListView.as_view(),    name='documents'),
    path('documents/deposer/',      views.DocumentCreateView.as_view(),  name='document_creer'),
]
