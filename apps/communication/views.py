# ============================================================
#  apps/communication/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone

from .models import Annonce, Message, Notification
from .forms import AnnonceForm, MessageForm
from apps.core.permissions import AdminOuCenseurMixin, ToutLeMondeMixin, EnseignantOuPlusMixin


# ============================================================
#  VUE 1 : Tableau de bord communication
# ============================================================
class CommunicationDashboardView(ToutLeMondeMixin, View):
    template_name = 'communication/dashboard.html'

    def get(self, request):
        user = request.user

        # Annonces actives selon le rôle de l'utilisateur
        annonces = Annonce.objects.filter(
            est_publiee=True
        ).exclude(
            date_expiration__lt=timezone.now().date()
        ).filter(
            destinataires__in=['tous', self._get_destinataire_code(user)]
        ).order_by('-est_epinglee', '-date_publication')[:10]

        # Messages non lus
        messages_non_lus = Message.objects.filter(
            destinataire=user, lu=False
        ).count()

        # Notifications non lues
        notifications = Notification.objects.filter(
            destinataire=user, lu=False
        ).order_by('-created_at')[:5]

        return render(request, self.template_name, {
            'annonces':          annonces,
            'messages_non_lus':  messages_non_lus,
            'notifications':     notifications,
            'titre_page':        'Communication',
        })

    def _get_destinataire_code(self, user):
        """Retourne le code destinataire selon le rôle"""
        mapping = {
            'enseignant': 'enseignants',
            'parent':     'parents',
            'eleve':      'eleves',
            'admin':      'personnel',
            'censeur':    'personnel',
        }
        return mapping.get(user.role, 'tous')


# ============================================================
#  VUES ANNONCES
# ============================================================
class AnnonceListView(ToutLeMondeMixin, ListView):
    model               = Annonce
    template_name       = 'communication/annonces.html'
    context_object_name = 'annonces'
    paginate_by         = 15

    def get_queryset(self):
        return Annonce.objects.filter(
            est_publiee=True
        ).order_by('-est_epinglee', '-date_publication')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Annonces'
        return ctx


class AnnonceDetailView(ToutLeMondeMixin, DetailView):
    model               = Annonce
    template_name       = 'communication/annonce_detail.html'
    context_object_name = 'annonce'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = self.object.titre
        return ctx


class AnnonceCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Annonce
    form_class    = AnnonceForm
    template_name = 'communication/annonce_form.html'
    success_url   = reverse_lazy('communication:annonces')

    def form_valid(self, form):
        form.instance.auteur = self.request.user
        messages.success(self.request, "Annonce publiée avec succès.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']   = 'Nouvelle annonce'
        ctx['titre_bouton'] = 'Publier'
        return ctx


# ============================================================
#  VUES MESSAGERIE
# ============================================================
class BoiteReceptionView(ToutLeMondeMixin, ListView):
    """Boîte de réception de l'utilisateur connecté"""
    model               = Message
    template_name       = 'communication/boite_reception.html'
    context_object_name = 'messages_recus'
    paginate_by         = 20

    def get_queryset(self):
        return Message.objects.filter(
            destinataire=self.request.user
        ).select_related('expediteur').order_by('-date_envoi')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']      = 'Messagerie — Boîte de réception'
        ctx['nb_non_lus']      = self.get_queryset().filter(lu=False).count()
        ctx['messages_envoyes'] = Message.objects.filter(
            expediteur=self.request.user
        ).count()
        return ctx


class MessageDetailView(ToutLeMondeMixin, DetailView):
    model               = Message
    template_name       = 'communication/message_detail.html'
    context_object_name = 'message'

    def get_object(self):
        msg = get_object_or_404(Message, pk=self.kwargs['pk'])
        # Marque comme lu si c'est le destinataire qui consulte
        if msg.destinataire == self.request.user:
            msg.marquer_lu()
        return msg

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']    = self.object.sujet
        ctx['form_reponse']  = MessageForm(
            expediteur=self.request.user,
            initial={
                'destinataire': self.object.expediteur,
                'sujet':        f"Re: {self.object.sujet}",
            }
        )
        return ctx


class MessageCreateView(ToutLeMondeMixin, View):
    template_name = 'communication/message_form.html'

    def get(self, request):
        form = MessageForm(expediteur=request.user)
        return render(request, self.template_name, {
            'form':         form,
            'titre_page':   'Nouveau message',
            'titre_bouton': 'Envoyer',
        })

    def post(self, request):
        form = MessageForm(request.POST, expediteur=request.user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.expediteur = request.user
            msg.save()

            # Crée une notification pour le destinataire
            Notification.envoyer(
                destinataire=msg.destinataire,
                type_notif='systeme',
                titre=f"Nouveau message de {request.user.get_full_name()}",
                message=msg.sujet,
                lien=f'/communication/messages/{msg.pk}/',
            )

            messages.success(request, f"Message envoyé à {msg.destinataire.get_full_name()}.")
            return redirect('communication:boite_reception')

        return render(request, self.template_name, {'form': form})


# ============================================================
#  VUES NOTIFICATIONS
# ============================================================
class NotificationListView(ToutLeMondeMixin, ListView):
    model               = Notification
    template_name       = 'communication/notifications.html'
    context_object_name = 'notifications'
    paginate_by         = 20

    def get_queryset(self):
        return Notification.objects.filter(
            destinataire=self.request.user
        ).order_by('-created_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Mes notifications'
        ctx['nb_non_lues'] = self.get_queryset().filter(lu=False).count()
        return ctx


class MarquerNotificationsLuesView(ToutLeMondeMixin, View):
    """Marque toutes les notifications comme lues"""
    def post(self, request):
        Notification.objects.filter(
            destinataire=request.user, lu=False
        ).update(lu=True)
        messages.success(request, "Toutes les notifications ont été marquées comme lues.")
        return redirect('communication:notifications')
