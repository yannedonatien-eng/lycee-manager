# ============================================================
#  apps/communication/urls.py
# ============================================================

from django.urls import path
from . import views
from .views_sms import SMSDashboardView, SMSHistoriqueView

app_name = 'communication'

urlpatterns = [
    path('',                            views.CommunicationDashboardView.as_view(), name='dashboard'),
    path('annonces/',                   views.AnnonceListView.as_view(),            name='annonces'),
    path('annonces/nouvelle/',          views.AnnonceCreateView.as_view(),          name='annonce_creer'),
    path('annonces/<int:pk>/',          views.AnnonceDetailView.as_view(),          name='annonce_detail'),
    path('messages/',                   views.BoiteReceptionView.as_view(),         name='boite_reception'),
    path('messages/nouveau/',           views.MessageCreateView.as_view(),          name='message_creer'),
    path('messages/<int:pk>/',          views.MessageDetailView.as_view(),          name='message_detail'),
    path('notifications/',              views.NotificationListView.as_view(),       name='notifications'),
    path('notifications/lues/',         views.MarquerNotificationsLuesView.as_view(), name='notifs_lues'),
    path('sms/',             SMSDashboardView.as_view(),   name='sms_dashboard'),
    path('sms/historique/',  SMSHistoriqueView.as_view(),  name='sms_historique'),
]
