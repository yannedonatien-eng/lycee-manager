# ============================================================
#  apps/scolarite/views_coris.py
#
#  Vues pour le paiement Coris Money des frais de scolarité.
#
#  URLS AJOUTÉES :
#  /scolarite/coris/payer/<frais_pk>/   → Formulaire de paiement
#  /scolarite/coris/statut/<pk>/        → Vérification statut (polling)
#  /scolarite/coris/webhook/            → Webhook Coris Bank (POST)
#  /scolarite/coris/historique/         → Historique des transactions
# ============================================================

import json
import logging
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from apps.core.permissions import AdminOuCenseurMixin
from .models import FraisScolarite, Paiement
from .coris_money import (
    initier_paiement, verifier_statut, traiter_webhook
)

logger = logging.getLogger(__name__)


class PaiementCorisFormView(AdminOuCenseurMixin, View):
    """
    Formulaire pour initier un paiement Coris Money.
    L'admin saisit le numéro Coris du parent et le montant.
    """
    template_name = 'scolarite/coris_paiement.html'

    def get(self, request, frais_pk):
        frais = get_object_or_404(
            FraisScolarite.objects.select_related(
                'eleve', 'tarif__niveau', 'annee_scolaire'
            ),
            pk=frais_pk
        )

        # Pré-remplit le numéro du tuteur si disponible
        telephone_tuteur = ''
        lien = frais.eleve.liens_familiaux.filter(est_principal=True).first()
        if lien and lien.tuteur:
            telephone_tuteur = lien.tuteur.telephone or ''

        return render(request, self.template_name, {
            'frais':             frais,
            'telephone_tuteur':  telephone_tuteur,
            'solde_restant':     frais.solde_restant,
            'titre_page':        f'Paiement Coris Money — {frais.eleve.nom_complet}',
        })

    def post(self, request, frais_pk):
        frais = get_object_or_404(FraisScolarite, pk=frais_pk)

        # La directrice ne peut pas effectuer de paiement
        if not request.user.peut_effectuer_paiement:
            messages.error(
                request,
                "Vous n'avez pas les droits pour effectuer un paiement. "
                "Contactez le caissier ou l'intendant(e)."
            )
            return redirect('scolarite:detail', pk=frais_pk)

        telephone = request.POST.get('telephone', '').strip()
        montant_str = request.POST.get('montant', '').strip()

        # Validation
        if not telephone:
            messages.error(request, "Numéro Coris Money obligatoire.")
            return redirect('scolarite:coris_payer', frais_pk=frais_pk)

        try:
            montant = Decimal(montant_str)
            if montant <= 0:
                raise ValueError
        except (ValueError, Exception):
            messages.error(request, "Montant invalide.")
            return redirect('scolarite:coris_payer', frais_pk=frais_pk)

        # Vérifie que le montant est un multiple de 1 000
        if montant % 1000 != 0:
            montant_suggere = int(montant // 1000 * 1000)
            messages.error(
                request,
                f"Le montant doit être un multiple de 1 000 FCFA. "
                f"Suggestion : {montant_suggere:,} FCFA.".replace(',', ' ')
            )
            return redirect('scolarite:coris_payer', frais_pk=frais_pk)

        if montant > frais.solde_restant:
            messages.warning(
                request,
                f"Le montant saisi ({int(montant):,} FCFA) dépasse le solde "
                f"restant ({int(frais.solde_restant):,} FCFA). "
                f"Montant ajusté au solde.".replace(',', ' ')
            )
            montant = frais.solde_restant

        # Initie le paiement via Coris Money
        resultat = initier_paiement(
            telephone=telephone,
            montant=montant,
            frais_id=frais.pk,
            description=(
                f"Frais scolarité {frais.annee_scolaire} — "
                f"{frais.eleve.nom_complet}"
            ),
        )

        if resultat['succes']:
            if resultat['statut'] == 'confirme':
                # Simulation : paiement déjà enregistré
                messages.success(
                    request,
                    f"✓ Paiement de {int(montant):,} FCFA enregistré ! "
                    f"Référence : {resultat['transaction_id']}".replace(',', ' ')
                )
            else:
                # Mode réel : en attente de confirmation du parent
                request.session[f'coris_pending_{frais.pk}'] = resultat['transaction_id']
                messages.info(
                    request,
                    f"📱 {resultat['message']}"
                )

            return redirect('scolarite:detail', pk=frais_pk)

        else:
            messages.error(request, f"Échec : {resultat['message']}")
            return redirect('scolarite:coris_payer', frais_pk=frais_pk)


class VerifierStatutCorisView(LoginRequiredMixin, View):
    """
    API JSON pour vérifier le statut d'un paiement en attente.
    Appelée par le JS en polling toutes les 5 secondes.
    """

    def get(self, request, transaction_id):
        resultat = verifier_statut(transaction_id)
        return JsonResponse({
            'statut':  resultat.get('statut', 'erreur'),
            'message': resultat.get('message', ''),
        })


@method_decorator(csrf_exempt, name='dispatch')
class WebhookCorisView(View):
    """
    Endpoint webhook appelé par les serveurs Coris Bank
    pour confirmer qu'un paiement a été validé par le parent.

    ⚠️ CSRF désactivé car Coris Bank n'envoie pas de token CSRF.
    La sécurité est assurée par la vérification HMAC de la signature.

    URL : /scolarite/coris/webhook/
    Méthode : POST
    """

    def post(self, request):
        signature = request.headers.get('X-Coris-Signature', '')
        body = request.body

        logger.info(f"Webhook Coris reçu — {len(body)} bytes")

        resultat = traiter_webhook(
            request_body=body,
            signature_header=signature,
        )

        if resultat['succes']:
            return JsonResponse({'status': 'ok'}, status=200)
        else:
            return JsonResponse(
                {'status': 'error', 'message': resultat['message']},
                status=400
            )

    def get(self, request):
        """Confirmation que le webhook est actif (pour Coris Bank)"""
        return JsonResponse({
            'status':  'ok',
            'message': 'Webhook Coris Money actif — Lycée LMWPO',
        })


class HistoriqueCorisView(AdminOuCenseurMixin, View):
    """
    Historique de tous les paiements Coris Money.
    """
    template_name = 'scolarite/coris_historique.html'

    def get(self, request):
        paiements = Paiement.objects.filter(
            mode_paiement__in=['coris_money', 'orange_money']
        ).select_related(
            'frais__eleve', 'frais__annee_scolaire', 'encaisse_par'
        ).order_by('-created_at')[:200]

        # Statistiques
        from django.db.models import Sum, Count
        stats = Paiement.objects.filter(
            mode_paiement='coris_money'
        ).aggregate(
            total_montant=Sum('montant'),
            nb_paiements=Count('id'),
        )

        return render(request, self.template_name, {
            'paiements':     paiements,
            'stats':         stats,
            'titre_page':    'Paiements Coris Money',
        })
