# ============================================================
#  apps/scolarite/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.db.models import Sum, Q, Count
from django.utils import timezone

from .models import TarifScolarite, FraisScolarite, Paiement, Echeancier
from .forms import (
    TarifScolariteForm, FraisScolariteForm,
    PaiementForm, RechercheScolariteForm
)
from apps.core.permissions import AdminOuCenseurMixin, ToutLeMondeMixin
from apps.core.models import AnneeScolaire
from apps.eleves.models import Eleve, Inscription


# ============================================================
#  VUE 1 : Tableau de bord scolarité
# ============================================================
class ScolariteDashboardView(AdminOuCenseurMixin, View):
    template_name = 'scolarite/dashboard.html'

    def get(self, request):
        annee = AnneeScolaire.get_active()

        frais_annee = FraisScolarite.objects.filter(
            annee_scolaire=annee
        ) if annee else FraisScolarite.objects.none()

        # Statistiques financières
        stats = {
            'nb_eleves':        frais_annee.count(),
            'total_attendu':    frais_annee.aggregate(
                                    t=Sum('montant_du')
                                )['t'] or 0,
            'total_percu':      frais_annee.aggregate(
                                    t=Sum('montant_paye')
                                )['t'] or 0,
            'nb_soldes':        frais_annee.filter(statut='solde').count(),
            'nb_partiels':      frais_annee.filter(statut='partiel').count(),
            'nb_non_payes':     frais_annee.filter(statut='non_paye').count(),
            'nb_exoneres':      frais_annee.filter(statut='exonere').count(),
        }

        # Calcul du taux de recouvrement
        if stats['total_attendu'] > 0:
            stats['taux_recouvrement'] = round(
                float(stats['total_percu']) / float(stats['total_attendu']) * 100, 1
            )
        else:
            stats['taux_recouvrement'] = 0

        # Solde restant à collecter
        stats['solde_restant'] = stats['total_attendu'] - stats['total_percu']

        # Derniers paiements reçus aujourd'hui
        paiements_aujourd_hui = Paiement.objects.filter(
            date_paiement=timezone.now().date()
        ).select_related(
            'frais__eleve', 'encaisse_par'
        ).order_by('-created_at')[:10]

        # Élèves en retard (date limite dépassée, non soldés)
        en_retard = FraisScolarite.objects.filter(
            annee_scolaire=annee,
            statut__in=['non_paye', 'partiel'],
            date_limite__lt=timezone.now().date(),
        ).select_related('eleve')[:10]

        return render(request, self.template_name, {
            'stats':                  stats,
            'paiements_aujourd_hui':  paiements_aujourd_hui,
            'en_retard':              en_retard,
            'annee_active':           annee,
            'titre_page':             'Frais de scolarité',
        })


# ============================================================
#  VUE 2 : Liste des frais de scolarité
# ============================================================
class FraisListView(AdminOuCenseurMixin, ListView):
    model               = FraisScolarite
    template_name       = 'scolarite/liste_frais.html'
    context_object_name = 'frais_list'
    paginate_by         = 25

    def get_queryset(self):
        annee = AnneeScolaire.get_active()
        qs = FraisScolarite.objects.filter(
            annee_scolaire=annee
        ).select_related(
            'eleve', 'tarif__niveau', 'annee_scolaire'
        ).order_by('statut', 'eleve__nom')

        self.form = RechercheScolariteForm(self.request.GET)
        if self.form.is_valid():
            q      = self.form.cleaned_data.get('q')
            classe = self.form.cleaned_data.get('classe')
            statut = self.form.cleaned_data.get('statut')

            if q:
                qs = qs.filter(
                    Q(eleve__nom__icontains=q) |
                    Q(eleve__prenom__icontains=q) |
                    Q(eleve__matricule__icontains=q)
                )
            if classe:
                qs = qs.filter(
                    eleve__inscriptions__classe=classe,
                    eleve__inscriptions__annee_scolaire=annee,
                )
            if statut:
                qs = qs.filter(statut=statut)

        return qs.distinct()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form']        = self.form
        ctx['titre_page']  = 'Frais de scolarité'
        ctx['total_percu'] = self.get_queryset().aggregate(
            t=Sum('montant_paye')
        )['t'] or 0
        return ctx


# ============================================================
#  VUE 3 : Détail des frais d'un élève
# ============================================================
class FraisDetailView(AdminOuCenseurMixin, DetailView):
    model               = FraisScolarite
    template_name       = 'scolarite/detail_frais.html'
    context_object_name = 'frais'

    def get_queryset(self):
        return FraisScolarite.objects.select_related(
            'eleve', 'tarif__niveau', 'annee_scolaire'
        ).prefetch_related('paiements', 'echeances')

    def get_context_data(self, **kwargs):
        ctx   = super().get_context_data(**kwargs)
        frais = self.object
        ctx['paiements']    = frais.paiements.order_by('-date_paiement')
        ctx['echeances']    = frais.echeances.order_by('numero_tranche')
        ctx['form_paiement'] = PaiementForm(frais=frais)
        ctx['titre_page']   = f'Scolarité — {frais.eleve.nom_complet}'
        return ctx


# ============================================================
#  VUE 4 : Créer les frais de scolarité d'un élève
# ============================================================
class FraisCreateView(AdminOuCenseurMixin, View):
    """
    Crée le compte de scolarité d'un élève.
    Pré-remplit avec le tarif du niveau de l'élève.
    """
    template_name = 'scolarite/frais_form.html'

    def get(self, request, eleve_pk):
        eleve  = get_object_or_404(Eleve, pk=eleve_pk)
        annee  = AnneeScolaire.get_active()

        # Cherche le tarif correspondant au niveau de l'élève
        tarif_initial = None
        classe = eleve.classe_actuelle
        if classe and annee:
            tarif_initial = TarifScolarite.objects.filter(
                annee_scolaire=annee,
                niveau=classe.niveau,
            ).first()

        initial = {}
        if tarif_initial:
            initial['tarif']      = tarif_initial
            initial['montant_du'] = tarif_initial.montant_total

        form = FraisScolariteForm(initial=initial)
        return render(request, self.template_name, {
            'eleve':      eleve,
            'form':       form,
            'titre_page': f'Créer le compte scolarité — {eleve.nom_complet}',
        })

    def post(self, request, eleve_pk):
        eleve = get_object_or_404(Eleve, pk=eleve_pk)
        annee = AnneeScolaire.get_active()
        form  = FraisScolariteForm(request.POST)

        if form.is_valid():
            # Vérifie qu'un compte n'existe pas déjà
            if FraisScolarite.objects.filter(
                eleve=eleve, annee_scolaire=annee
            ).exists():
                messages.error(
                    request,
                    f"{eleve.nom_complet} a déjà un compte de scolarité "
                    f"pour l'année {annee}."
                )
                return redirect('scolarite:detail', pk=FraisScolarite.objects.get(
                    eleve=eleve, annee_scolaire=annee
                ).pk)

            frais                = form.save(commit=False)
            frais.eleve          = eleve
            frais.annee_scolaire = annee
            frais.save()

            # Génère l'échéancier si le tarif a plusieurs tranches
            if frais.tarif and frais.tarif.nb_tranches > 1:
                self._generer_echeancier(frais)

            messages.success(
                request,
                f"Compte scolarité créé pour {eleve.nom_complet}."
            )
            return redirect('scolarite:detail', pk=frais.pk)

        return render(request, self.template_name, {
            'eleve': eleve, 'form': form
        })

    def _generer_echeancier(self, frais):
        """Génère automatiquement les tranches de l'échéancier"""
        tarif         = frais.tarif
        nb_tranches   = tarif.nb_tranches
        montant_tranche = frais.montant_du // nb_tranches
        today         = timezone.now().date()

        for i in range(1, nb_tranches + 1):
            # Échelonne les tranches tous les 3 mois
            from datetime import timedelta
            date_echeance = today.replace(
                month=((today.month - 1 + (i - 1) * 3) % 12) + 1
            )
            Echeancier.objects.create(
                frais=frais,
                numero_tranche=i,
                montant=montant_tranche,
                date_echeance=date_echeance,
            )


# ============================================================
#  VUE 5 : Enregistrer un paiement
# ============================================================
class PaiementCreateView(AdminOuCenseurMixin, View):
    """
    Enregistre un paiement pour les frais de scolarité d'un élève.
    C'est la vue utilisée quotidiennement par le caissier.
    La directrice peut VOIR la scolarité mais NE PEUT PAS enregistrer de paiement.
    """

    def post(self, request, frais_pk):
        frais = get_object_or_404(FraisScolarite, pk=frais_pk)

        # Vérifie que la directrice ne peut pas effectuer de paiement
        if not request.user.peut_effectuer_paiement:
            messages.error(
                request,
                "Vous n'avez pas les droits pour enregistrer un paiement. "
                "Contactez le caissier ou l'intendant(e)."
            )
            return redirect('scolarite:detail', pk=frais.pk)

        if frais.est_solde:
            messages.info(request, "Les frais de cet élève sont déjà soldés.")
            return redirect('scolarite:detail', pk=frais.pk)

        form = PaiementForm(frais=frais, data=request.POST)

        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.frais        = frais
            paiement.encaisse_par = request.user
            paiement.save()

            messages.success(
                request,
                f"Paiement de {int(paiement.montant):,} FCFA enregistré. "
                f"N° reçu : {paiement.numero_recu}. "
                f"Solde restant : {int(frais.solde_restant):,} FCFA."
            )
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")

        return redirect('scolarite:detail', pk=frais.pk)


# ============================================================
#  VUE 6 : Initialisation en masse des frais
# ============================================================
class InitialiserFraisView(AdminOuCenseurMixin, View):
    """
    Crée automatiquement les comptes de scolarité pour TOUS
    les élèves inscrits qui n'en ont pas encore.
    Utilité : début d'année scolaire.
    """
    template_name = 'scolarite/initialiser.html'

    def get(self, request):
        annee = AnneeScolaire.get_active()
        # Élèves inscrits sans compte scolarité
        eleves_sans_compte = Inscription.objects.filter(
            annee_scolaire=annee,
            actif=True,
        ).exclude(
            eleve__frais_scolarite__annee_scolaire=annee
        ).select_related('eleve', 'classe__niveau').count()

        return render(request, self.template_name, {
            'eleves_sans_compte': eleves_sans_compte,
            'annee':              annee,
            'titre_page':         'Initialiser les frais de scolarité',
        })

    def post(self, request):
        annee   = AnneeScolaire.get_active()
        crees   = 0
        ignores = 0

        inscriptions = Inscription.objects.filter(
            annee_scolaire=annee,
            actif=True,
        ).exclude(
            eleve__frais_scolarite__annee_scolaire=annee
        ).select_related('eleve', 'classe__niveau')

        for inscription in inscriptions:
            eleve = inscription.eleve
            niveau = inscription.classe.niveau

            # Cherche le tarif pour ce niveau
            tarif = TarifScolarite.objects.filter(
                annee_scolaire=annee,
                niveau=niveau,
            ).first()

            if not tarif:
                ignores += 1
                continue

            FraisScolarite.objects.create(
                eleve=eleve,
                annee_scolaire=annee,
                tarif=tarif,
                montant_du=tarif.montant_total,
            )
            crees += 1

        messages.success(
            request,
            f"{crees} compte(s) de scolarité créé(s). "
            f"{ignores} élève(s) ignoré(s) (tarif manquant)."
        )
        return redirect('scolarite:dashboard')


# ============================================================
#  VUE 7 : Tarifs de scolarité
# ============================================================
class TarifListView(AdminOuCenseurMixin, ListView):
    model               = TarifScolarite
    template_name       = 'scolarite/tarifs.html'
    context_object_name = 'tarifs'

    def get_queryset(self):
        annee = AnneeScolaire.get_active()
        return TarifScolarite.objects.filter(
            annee_scolaire=annee
        ).select_related('niveau', 'annee_scolaire').order_by('niveau__ordre')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Tarifs de scolarité'
        ctx['form']       = TarifScolariteForm()
        return ctx


class TarifCreateView(AdminOuCenseurMixin, CreateView):
    model         = TarifScolarite
    form_class    = TarifScolariteForm
    template_name = 'scolarite/tarif_form.html'
    success_url   = reverse_lazy('scolarite:tarifs')

    def form_valid(self, form):
        messages.success(
            self.request,
            f"Tarif pour {form.instance.niveau} créé : "
            f"{int(form.instance.montant_total):,} FCFA."
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Définir un tarif'
        return ctx


# ============================================================
#  VUE 8 : Rapport de recouvrement
# ============================================================
class RapportRecouvrementView(AdminOuCenseurMixin, View):
    """
    Rapport financier montrant le taux de recouvrement
    des frais de scolarité par classe.
    """
    template_name = 'scolarite/rapport.html'

    def get(self, request):
        annee   = AnneeScolaire.get_active()
        from apps.eleves.models import Classe

        classes = Classe.objects.filter(
            annee_scolaire=annee
        ).select_related('niveau').order_by('niveau__ordre', 'lettre')

        rapport = []
        for classe in classes:
            # Élèves de cette classe avec leur frais
            frais_classe = FraisScolarite.objects.filter(
                annee_scolaire=annee,
                eleve__inscriptions__classe=classe,
                eleve__inscriptions__annee_scolaire=annee,
            )

            agg = frais_classe.aggregate(
                total_du=Sum('montant_du'),
                total_paye=Sum('montant_paye'),
            )
            total_du    = agg['total_du']    or 0
            total_paye  = agg['total_paye']  or 0
            taux        = round(float(total_paye) / float(total_du) * 100, 1) if total_du > 0 else 0

            rapport.append({
                'classe':      classe,
                'nb_eleves':   frais_classe.count(),
                'total_du':    total_du,
                'total_paye':  total_paye,
                'solde':       total_du - total_paye,
                'taux':        taux,
                'nb_soldes':   frais_classe.filter(statut='solde').count(),
                'nb_non_payes': frais_classe.filter(statut='non_paye').count(),
            })

        return render(request, self.template_name, {
            'rapport':     rapport,
            'annee':       annee,
            'titre_page':  'Rapport de recouvrement',
        })
