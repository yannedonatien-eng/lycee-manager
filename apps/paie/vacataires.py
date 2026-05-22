# ============================================================
#  apps/paie/vacataires.py
#
#  Module de gestion de la paie des enseignants vacataires.
#
#  FONCTIONNEMENT :
#  ────────────────
#  1. L'admin définit un TauxVacataire par catégorie
#     Ex : "Professeur vacataire BAC" → 3 000 FCFA/heure
#
#  2. Chaque mois, on saisit le relevé d'heures du vacataire
#     (ou on le calcule automatiquement depuis l'EDT)
#
#  3. Le système calcule :
#     Montant = heures_nettes × taux_horaire
#     (sans CNSS, sans ancienneté, sans indemnités fixes)
#
#  4. On génère un état de paiement et on enregistre le virement
# ============================================================

from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views import View
from django.db.models import Sum, Count, Q
from django.utils import timezone

from apps.core.permissions import AdminOuCenseurMixin
from apps.core.models import AnneeScolaire
from apps.personnel.models import Enseignant, ReleverHeuresVacataire, TauxVacataire


# ============================================================
#  DASHBOARD VACATAIRES
# ============================================================

class VacatairesDashboardView(AdminOuCenseurMixin, View):
    """
    Tableau de bord des vacataires.
    Affiche la liste des vacataires et leur état de paiement du mois.
    """
    template_name = 'paie/vacataires/dashboard.html'

    def get(self, request):
        annee = AnneeScolaire.get_active()
        mois  = int(request.GET.get('mois', timezone.now().month))
        an    = int(request.GET.get('annee', timezone.now().year))

        # Liste des enseignants vacataires
        vacataires = Enseignant.objects.filter(
            contrats__type_contrat='vacataire',
            contrats__statut='actif',
        ).select_related(
            'user', 'categorie'
        ).distinct()

        # Relevés du mois en cours
        releves = ReleverHeuresVacataire.objects.filter(
            mois=mois, annee=an
        ).select_related('enseignant__user', 'enseignant__categorie')

        releves_dict = {r.enseignant_id: r for r in releves}

        # Construit le tableau de bord
        tableau = []
        total_a_payer = Decimal('0')

        for vac in vacataires:
            releve = releves_dict.get(vac.pk)
            montant = releve.montant_total if releve else Decimal('0')
            total_a_payer += montant

            tableau.append({
                'vacataire':  vac,
                'releve':     releve,
                'montant':    montant,
                'a_releve':   releve is not None,
                'valide':     releve.valide if releve else False,
            })

        # Stats
        nb_avec_releve   = sum(1 for t in tableau if t['a_releve'])
        nb_valides       = sum(1 for t in tableau if t['valide'])
        nb_sans_releve   = len(tableau) - nb_avec_releve

        return render(request, self.template_name, {
            'tableau':        tableau,
            'mois':           mois,
            'annee_val':      an,
            'annee':          annee,
            'total_a_payer':  total_a_payer,
            'nb_vacataires':  len(tableau),
            'nb_avec_releve': nb_avec_releve,
            'nb_valides':     nb_valides,
            'nb_sans_releve': nb_sans_releve,
            'titre_page':     f'Paie vacataires — {_nom_mois(mois)} {an}',
            'mois_liste':     _liste_mois(),
            'annees_liste':   [2024, 2025, 2026, 2027],
        })


# ============================================================
#  SAISIE / MODIFICATION D'UN RELEVÉ D'HEURES
# ============================================================

class ReleverHeuresView(AdminOuCenseurMixin, View):
    """
    Saisie ou modification du relevé d'heures mensuel d'un vacataire.
    """
    template_name = 'paie/vacataires/releve_form.html'

    def get(self, request, enseignant_pk, mois, annee):
        enseignant = get_object_or_404(
            Enseignant.objects.select_related('user', 'categorie'),
            pk=enseignant_pk
        )
        annee_scolaire = AnneeScolaire.get_active()

        releve, _ = ReleverHeuresVacataire.objects.get_or_create(
            enseignant=enseignant,
            mois=mois,
            annee=annee,
            defaults={
                'annee_scolaire': annee_scolaire,
                'heures_cours': 0,
            }
        )

        # Calcul automatique depuis l'EDT
        if releve.heures_cours == 0:
            try:
                releve.calculer_depuis_edt()
            except Exception:
                pass

        # Taux horaire
        try:
            taux = enseignant.categorie.taux_vacataire
        except Exception:
            taux = None

        return render(request, self.template_name, {
            'enseignant':    enseignant,
            'releve':        releve,
            'taux':          taux,
            'mois':          mois,
            'annee_val':     annee,
            'nom_mois':      _nom_mois(mois),
            'titre_page':    f'Relevé heures — {enseignant.user.get_full_name()}',
        })

    def post(self, request, enseignant_pk, mois, annee):
        enseignant     = get_object_or_404(Enseignant, pk=enseignant_pk)
        annee_scolaire = AnneeScolaire.get_active()

        releve, _ = ReleverHeuresVacataire.objects.get_or_create(
            enseignant=enseignant,
            mois=mois,
            annee=annee,
            defaults={'annee_scolaire': annee_scolaire}
        )

        # Mise à jour des heures
        try:
            releve.heures_cours       = Decimal(request.POST.get('heures_cours', '0') or '0')
            releve.heures_preparation = Decimal(request.POST.get('heures_preparation', '0') or '0')
            releve.heures_absence     = Decimal(request.POST.get('heures_absence', '0') or '0')
            releve.observations       = request.POST.get('observations', '')
            releve.annee_scolaire     = annee_scolaire
            releve.save()

            messages.success(
                request,
                f"Relevé de {enseignant.user.get_full_name()} enregistré. "
                f"Montant : {int(releve.montant_total):,} FCFA.".replace(',', ' ')
            )
        except Exception as e:
            messages.error(request, f"Erreur : {e}")

        return redirect('paie:vacataires_dashboard')


# ============================================================
#  VALIDATION D'UN RELEVÉ
# ============================================================

class ValiderReleverView(AdminOuCenseurMixin, View):
    """Valide un relevé d'heures — déclenche le paiement."""

    def post(self, request, releve_pk):
        releve = get_object_or_404(ReleverHeuresVacataire, pk=releve_pk)

        if releve.montant_total <= 0:
            messages.error(request, "Impossible de valider un relevé à 0 FCFA.")
            return redirect('paie:vacataires_dashboard')

        releve.valide     = True
        releve.valide_par = request.user
        releve.save()

        # Enregistre le virement
        _enregistrer_virement_vacataire(releve, request.user)

        messages.success(
            request,
            f"Relevé de {releve.enseignant.user.get_full_name()} validé. "
            f"Virement de {int(releve.montant_total):,} FCFA enregistré.".replace(',', ' ')
        )
        return redirect('paie:vacataires_dashboard')


# ============================================================
#  ÉTAT DE PAIEMENT MENSUEL (impression)
# ============================================================

class EtatPaiementVacatairesView(AdminOuCenseurMixin, View):
    """
    Génère l'état de paiement mensuel de tous les vacataires.
    Imprimable pour la comptabilité.
    """
    template_name = 'paie/vacataires/etat_paiement.html'

    def get(self, request, mois, annee):
        releves = ReleverHeuresVacataire.objects.filter(
            mois=mois, annee=annee, valide=True
        ).select_related(
            'enseignant__user', 'enseignant__categorie',
            'enseignant__categorie__taux_vacataire',
        ).order_by('enseignant__user__last_name')

        total = sum(r.montant_total for r in releves)

        return render(request, self.template_name, {
            'releves':    releves,
            'total':      total,
            'mois':       mois,
            'annee_val':  annee,
            'nom_mois':   _nom_mois(mois),
            'titre_page': f'État paiement vacataires — {_nom_mois(mois)} {annee}',
            'date_impression': timezone.now(),
        })


# ============================================================
#  HELPERS
# ============================================================

def _nom_mois(numero):
    mois = {
        1: 'Janvier', 2: 'Février', 3: 'Mars', 4: 'Avril',
        5: 'Mai', 6: 'Juin', 7: 'Juillet', 8: 'Août',
        9: 'Septembre', 10: 'Octobre', 11: 'Novembre', 12: 'Décembre'
    }
    return mois.get(numero, '')


def _liste_mois():
    return [
        (1, 'Janvier'), (2, 'Février'), (3, 'Mars'), (4, 'Avril'),
        (5, 'Mai'), (6, 'Juin'), (7, 'Juillet'), (8, 'Août'),
        (9, 'Septembre'), (10, 'Octobre'), (11, 'Novembre'), (12, 'Décembre'),
    ]


def _enregistrer_virement_vacataire(releve, user):
    """Enregistre le virement dans le journal des paiements"""
    try:
        from .models import VirementSalaire
        VirementSalaire.objects.get_or_create(
            enseignant=releve.enseignant,
            mois=releve.mois,
            annee=releve.annee,
            defaults={
                'montant':      releve.montant_total,
                'mode':         'virement',
                'reference':    f"VAC-{releve.annee}{releve.mois:02d}-{releve.enseignant.pk}",
                'effectue_par': user,
                'statut':       'effectue',
            }
        )
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Virement vacataire non enregistré: {e}")
