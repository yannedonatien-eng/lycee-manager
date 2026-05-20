# ============================================================
#  apps/paie/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.db.models import Sum, Q
from django.utils import timezone

from .models import BulletinSalaire, RubriquePaie, VirementSalaire
from .forms import GenerationBulletinsForm, RubriquePaieForm, VirementForm, FiltreBulletinForm
from .calculs import generer_bulletins_masse, generer_bulletin
from apps.core.permissions import AdminOuCenseurMixin
from apps.core.models import AnneeScolaire
from apps.personnel.models import Enseignant, PersonnelAdmin


# ============================================================
#  VUE 1 : Tableau de bord de la paie
# ============================================================
class PaieDashboardView(AdminOuCenseurMixin, View):
    template_name = 'paie/dashboard.html'

    def get(self, request):
        annee   = AnneeScolaire.get_active()
        mois    = timezone.now().month
        annee_n = timezone.now().year

        # Stats du mois en cours
        bulletins_mois = BulletinSalaire.objects.filter(
            mois=mois, annee=annee_n
        )

        stats = {
            'nb_bulletins':    bulletins_mois.count(),
            'nb_valides':      bulletins_mois.filter(statut='valide').count(),
            'nb_payes':        bulletins_mois.filter(statut='paye').count(),
            'nb_brouillons':   bulletins_mois.filter(statut='brouillon').count(),
            'masse_salariale': bulletins_mois.aggregate(
                total=Sum('net_a_payer')
            )['total'] or 0,
        }

        # Derniers bulletins générés
        derniers_bulletins = BulletinSalaire.objects.select_related(
            'enseignant__user', 'personnel_admin__user'
        ).order_by('-created_at')[:10]

        return render(request, self.template_name, {
            'stats':             stats,
            'derniers_bulletins': derniers_bulletins,
            'mois_label':        dict(BulletinSalaire.MOIS_CHOIX).get(mois, ''),
            'annee':             annee_n,
            'titre_page':        'Paie & Salaires',
        })


# ============================================================
#  VUE 2 : Générer les bulletins en masse
# ============================================================
class GenerationBulletinsView(AdminOuCenseurMixin, View):
    """
    Génère les bulletins de TOUT le personnel
    pour un mois donné en un seul clic.
    """
    template_name = 'paie/generation.html'

    def get(self, request):
        form = GenerationBulletinsForm()
        return render(request, self.template_name, {
            'form':       form,
            'titre_page': 'Générer les bulletins de salaire',
            'nb_enseignants': Enseignant.objects.filter(statut='actif').count(),
            'nb_admin':       PersonnelAdmin.objects.filter(statut='actif').count(),
        })

    def post(self, request):
        form = GenerationBulletinsForm(request.POST)
        if form.is_valid():
            mois           = int(form.cleaned_data['mois'])
            annee          = form.cleaned_data['annee']
            annee_scolaire = form.cleaned_data['annee_scolaire']

            # Lance la génération
            resultats = generer_bulletins_masse(
                mois=mois,
                annee=annee,
                annee_scolaire=annee_scolaire,
                user=request.user,
            )

            mois_label = dict(BulletinSalaire.MOIS_CHOIX).get(mois, '')
            messages.success(
                request,
                f"{resultats['bulletins_generes']} bulletin(s) générés "
                f"pour {mois_label} {annee}."
            )

            if resultats['erreurs']:
                for erreur in resultats['erreurs']:
                    messages.warning(request, f"Erreur : {erreur}")

            return redirect('paie:liste_bulletins')

        return render(request, self.template_name, {'form': form})


# ============================================================
#  VUE 3 : Liste des bulletins
# ============================================================
class BulletinListView(AdminOuCenseurMixin, ListView):
    model               = BulletinSalaire
    template_name       = 'paie/liste_bulletins.html'
    context_object_name = 'bulletins'
    paginate_by         = 25

    def get_queryset(self):
        qs = BulletinSalaire.objects.select_related(
            'enseignant__user', 'personnel_admin__user',
            'annee_scolaire'
        ).order_by('-annee', '-mois')

        # Applique les filtres
        form = FiltreBulletinForm(self.request.GET)
        if form.is_valid():
            mois   = form.cleaned_data.get('mois')
            annee  = form.cleaned_data.get('annee')
            statut = form.cleaned_data.get('statut')

            if mois:   qs = qs.filter(mois=mois)
            if annee:  qs = qs.filter(annee=annee)
            if statut: qs = qs.filter(statut=statut)

        self.form = form
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form']       = self.form
        ctx['titre_page'] = 'Bulletins de salaire'

        # Total de la masse salariale filtrée
        ctx['total_masse'] = self.get_queryset().aggregate(
            total=Sum('net_a_payer')
        )['total'] or 0

        return ctx


# ============================================================
#  VUE 4 : Détail d'un bulletin
# ============================================================
class BulletinDetailView(AdminOuCenseurMixin, DetailView):
    model               = BulletinSalaire
    template_name       = 'paie/bulletin_detail.html'
    context_object_name = 'bulletin'

    def get_queryset(self):
        return BulletinSalaire.objects.select_related(
            'enseignant__user__enseignant_profil',
            'personnel_admin__user',
            'annee_scolaire',
            'genere_par', 'valide_par'
        ).prefetch_related('lignes__rubrique')

    def get_context_data(self, **kwargs):
        ctx     = super().get_context_data(**kwargs)
        bulletin = self.object

        # Sépare les lignes en gains et retenues
        ctx['gains']    = bulletin.lignes.filter(
            rubrique__type_rubrique='gain'
        ).order_by('rubrique__ordre_affichage')

        ctx['retenues'] = bulletin.lignes.filter(
            rubrique__type_rubrique='retenue'
        ).order_by('rubrique__ordre_affichage')

        ctx['titre_page'] = (
            f"Bulletin {bulletin.periode_label} — {bulletin.nom_agent}"
        )
        return ctx

    def post(self, request, *args, **kwargs):
        """Valider ou marquer comme payé"""
        bulletin = self.get_object()
        action   = request.POST.get('action')

        if action == 'valider' and bulletin.statut == 'brouillon':
            bulletin.valider(request.user)
            messages.success(request, f"Bulletin de {bulletin.nom_agent} validé.")

        elif action == 'payer' and bulletin.statut == 'valide':
            bulletin.marquer_paye()
            messages.success(request, f"Bulletin de {bulletin.nom_agent} marqué comme payé.")

        elif action == 'annuler':
            bulletin.statut = 'annule'
            bulletin.save()
            messages.warning(request, "Bulletin annulé.")

        return redirect('paie:bulletin_detail', pk=bulletin.pk)


# ============================================================
#  VUE 5 : Valider tous les bulletins d'un mois
# ============================================================
class ValiderBulletinsMoisView(AdminOuCenseurMixin, View):
    """Valide tous les bulletins brouillon d'un mois en une fois"""

    def post(self, request):
        mois  = request.POST.get('mois')
        annee = request.POST.get('annee')

        bulletins = BulletinSalaire.objects.filter(
            mois=mois, annee=annee, statut='brouillon'
        )
        nb = bulletins.count()
        bulletins.update(
            statut='valide',
            valide_par=request.user,
            date_validation=timezone.now()
        )
        mois_label = dict(BulletinSalaire.MOIS_CHOIX).get(int(mois), '')
        messages.success(
            request,
            f"{nb} bulletin(s) validé(s) pour {mois_label} {annee}."
        )
        return redirect('paie:liste_bulletins')


# ============================================================
#  VUE 6 : Rubriques de paie
# ============================================================
class RubriqueListView(AdminOuCenseurMixin, ListView):
    model               = RubriquePaie
    template_name       = 'paie/rubriques.html'
    context_object_name = 'rubriques'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Rubriques de paie'
        ctx['gains']    = self.get_queryset().filter(type_rubrique='gain')
        ctx['retenues'] = self.get_queryset().filter(type_rubrique='retenue')
        return ctx


class RubriqueCreateView(AdminOuCenseurMixin, CreateView):
    model         = RubriquePaie
    form_class    = RubriquePaieForm
    template_name = 'paie/rubrique_form.html'
    success_url   = reverse_lazy('paie:rubriques')

    def form_valid(self, form):
        messages.success(self.request, f"Rubrique « {form.instance.nom} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter une rubrique de paie'
        return ctx


# ============================================================
#  VUE 7 : Virements
# ============================================================
class VirementListView(AdminOuCenseurMixin, ListView):
    model               = VirementSalaire
    template_name       = 'paie/virements.html'
    context_object_name = 'virements'
    paginate_by         = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']  = 'Virements de salaire'
        ctx['total_verse'] = VirementSalaire.objects.filter(
            statut='effectue'
        ).aggregate(total=Sum('montant_total'))['total'] or 0
        return ctx


class VirementCreateView(AdminOuCenseurMixin, View):
    """
    Crée un virement groupé pour les bulletins validés
    d'un mois sélectionné.
    """
    template_name = 'paie/virement_form.html'

    def get(self, request):
        form = VirementForm()
        # Bulletins validés non encore payés
        bulletins_valides = BulletinSalaire.objects.filter(
            statut='valide'
        ).select_related('enseignant__user', 'personnel_admin__user')

        return render(request, self.template_name, {
            'form':              form,
            'bulletins_valides': bulletins_valides,
            'total':             bulletins_valides.aggregate(
                                    t=Sum('net_a_payer')
                                 )['t'] or 0,
            'titre_page':        'Nouveau virement',
        })

    def post(self, request):
        form           = VirementForm(request.POST)
        bulletins_ids  = request.POST.getlist('bulletins')

        if form.is_valid() and bulletins_ids:
            bulletins     = BulletinSalaire.objects.filter(
                pk__in=bulletins_ids, statut='valide'
            )
            montant_total = bulletins.aggregate(
                t=Sum('net_a_payer')
            )['t'] or 0

            virement = form.save(commit=False)
            virement.montant_total = montant_total
            virement.effectue_par  = request.user
            virement.save()
            virement.bulletins.set(bulletins)

            # Marque les bulletins comme payés
            bulletins.update(statut='paye')

            messages.success(
                request,
                f"Virement de {montant_total:,.0f} FCFA créé pour "
                f"{bulletins.count()} agent(s)."
            )
            return redirect('paie:virements')

        messages.error(request, "Sélectionnez au moins un bulletin et remplissez le formulaire.")
        return redirect('paie:virement_creer')
