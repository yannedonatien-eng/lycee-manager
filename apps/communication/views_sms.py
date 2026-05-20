# ============================================================
#  apps/communication/views_sms.py
# ============================================================

from django.views.generic import View, ListView
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from apps.core.permissions import AdminOuCenseurMixin
from apps.eleves.models import Eleve, Classe, Inscription
from apps.core.models import AnneeScolaire
from .sms import envoyer_sms, sms_relance_paiement, envoyer_sms_classe


class SMSDashboardView(AdminOuCenseurMixin, View):
    """Interface d'envoi de SMS"""
    template_name = 'communication/sms_dashboard.html'

    def get(self, request):
        annee   = AnneeScolaire.get_active()
        classes = Classe.objects.filter(
            annee_scolaire=annee
        ).select_related('niveau').order_by('niveau__ordre', 'lettre')

        # Statistiques SMS du jour
        try:
            from .models import LogSMS
            stats = {
                'envoyes_aujourd_hui': LogSMS.objects.filter(
                    envoye_le__date=timezone.now().date()
                ).count(),
                'echecs_aujourd_hui': LogSMS.objects.filter(
                    envoye_le__date=timezone.now().date(),
                    succes=False
                ).count(),
                'total': LogSMS.objects.count(),
            }
            historique = LogSMS.objects.select_related('eleve').order_by('-envoye_le')[:20]
        except Exception:
            stats     = {'envoyes_aujourd_hui': 0, 'echecs_aujourd_hui': 0, 'total': 0}
            historique = []

        return render(request, self.template_name, {
            'classes':    classes,
            'stats':      stats,
            'historique': historique,
            'titre_page': 'Alertes SMS',
        })

    def post(self, request):
        action = request.POST.get('action')
        annee  = AnneeScolaire.get_active()

        if action == 'sms_individuel':
            telephone = request.POST.get('telephone', '').strip()
            message   = request.POST.get('message', '').strip()

            if telephone and message:
                resultat = envoyer_sms(telephone=telephone, message=message)
                if resultat['succes']:
                    messages.success(request, f"SMS envoyé à {telephone}.")
                else:
                    messages.error(request, f"Échec : {resultat['message']}")
            else:
                messages.error(request, "Téléphone et message sont obligatoires.")

        elif action == 'sms_classe':
            classe_pk = request.POST.get('classe')
            message   = request.POST.get('message_classe', '').strip()

            if classe_pk and message:
                classe    = get_object_or_404(Classe, pk=classe_pk)
                resultats = envoyer_sms_classe(
                    classe=classe,
                    annee_scolaire=annee,
                    message=message,
                )
                messages.success(
                    request,
                    f"SMS envoyés : {resultats['envoyes']} succès, "
                    f"{resultats['echecs']} échec(s), "
                    f"{resultats['sans_tel']} sans téléphone."
                )
            else:
                messages.error(request, "Classe et message obligatoires.")

        elif action == 'relance_paiement':
            classe_pk = request.POST.get('classe_paiement')
            if classe_pk:
                classe = get_object_or_404(Classe, pk=classe_pk)
                inscriptions = Inscription.objects.filter(
                    classe=classe, annee_scolaire=annee, actif=True
                ).select_related('eleve')

                envoyes = 0
                for insc in inscriptions:
                    eleve = insc.eleve
                    frais = eleve.frais_scolarite.filter(
                        annee_scolaire=annee
                    ).first()

                    if frais and frais.solde_restant > 0:
                        r = sms_relance_paiement(eleve, frais.solde_restant)
                        if r['succes']:
                            envoyes += 1

                messages.success(
                    request,
                    f"{envoyes} SMS de relance envoyés pour {classe}."
                )

        return redirect('communication:sms_dashboard')


class SMSHistoriqueView(AdminOuCenseurMixin, ListView):
    """Historique complet des SMS envoyés"""
    template_name = 'communication/sms_historique.html'
    paginate_by   = 50

    def get_queryset(self):
        try:
            from .models import LogSMS
            return LogSMS.objects.select_related('eleve').order_by('-envoye_le')
        except Exception:
            return []

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Historique SMS'
        return ctx
