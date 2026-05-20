from django.urls import path
from . import views
from .pdf import BulletinPDFView, ClasseBulletinsPDFView

app_name = 'notes'

urlpatterns = [
    path('', views.NotesDashboardView.as_view(), name='dashboard'),
    path('saisie/filtre/', views.SaisieNotesFiltreView.as_view(), name='filtre_saisie'),
    path('saisie/', views.SaisieNotesView.as_view(), name='saisie_notes'),
    path('releve/<int:classe_pk>/', views.ReleveClasseView.as_view(), name='releve_classe'),
    path('bulletins/<int:classe_pk>/generer/', views.GenererBulletinsView.as_view(), name='generer_bulletins'),
    path('bulletins/<int:classe_pk>/<int:periode_pk>/', views.ListeBulletinsView.as_view(), name='liste_bulletins'),
    path('bulletins/detail/<int:pk>/', views.BulletinDetailView.as_view(), name='bulletin_detail'),
    # PDF
    path('bulletins/detail/<int:pk>/pdf/', BulletinPDFView.as_view(), name='bulletin_pdf'),
    path('bulletins/classe/<int:classe_pk>/periode/<int:periode_pk>/pdf/', ClasseBulletinsPDFView.as_view(), name='bulletins_classe_pdf'),
    path('periodes/', views.PeriodeListView.as_view(), name='periodes'),
    path('periodes/ajouter/', views.PeriodeCreateView.as_view(), name='periode_ajouter'),
]
