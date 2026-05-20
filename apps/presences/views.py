# ============================================================
#  apps/presences/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, View, UpdateView
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.db.models import Count, Q
from django.utils import timezone
from django.http import JsonResponse

from .models import FeuillePresence, LignePresence, Justification
from .forms import (
    FeuillePresenceForm, PointageFormSet,
    JustificationForm, TraitementJustificationForm,
    FiltreAbsenceForm
)
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin, ToutLeMondeMixin
from apps.core.models import AnneeScolaire
from apps.eleves.models import Eleve, Inscription


# ============================================================
#  VUE 1 : Tableau de bord des présences
# ============================================================
class PresencesDashboardView(EnseignantOuPlusMixin, View):
    """
    Page d'accueil du module présences.
    Affiche un résumé du jour : feuilles ouvertes, stats...
    """

    template_name = 'presences/dashboard.html'

    def get(self, request):
        annee    = AnneeScolaire.get_active()
        today    = timezone.now().date()

        # Feuilles du jour
        feuilles_aujourd_hui = FeuillePresence.objects.filter(
            date=today,
            annee_scolaire=annee,
        ).select_related('classe__niveau', 'creneau__matiere', 'enseignant__user')

        # Statistiques du jour
        lignes_aujourd_hui = LignePresence.objects.filter(
            feuille__date=today,
            feuille__annee_scolaire=annee,
        )
        stats = {
            'presents':  lignes_aujourd_hui.filter(statut='present').count(),
            'absents':   lignes_aujourd_hui.filter(statut__in=['absent','absent_justifie']).count(),
            'retards':   lignes_aujourd_hui.filter(statut='retard').count(),
            'total':     lignes_aujourd_hui.count(),
        }

        # Justifications en attente (pour l'admin/censeur)
        justifications_attente = 0
        if request.user.peut_gerer_paie:
            justifications_attente = Justification.objects.filter(
                statut='en_attente'
            ).count()

        return render(request, self.template_name, {
            'feuilles_aujourd_hui':   feuilles_aujourd_hui,
            'stats':                  stats,
            'justifications_attente': justifications_attente,
            'today':                  today,
            'titre_page':             'Présences & Absences',
        })


# ============================================================
#  VUE 2 : Créer une feuille de présence
# ============================================================
class FeuillePresenceCreateView(EnseignantOuPlusMixin, View):
    """
    Étape 1 : L'enseignant choisit la classe, le créneau et la date.
    Étape 2 : Django génère les lignes et redirige vers le pointage.
    """

    template_name = 'presences/nouvelle_feuille.html'

    def get(self, request):
        form = FeuillePresenceForm(user=request.user)
        return render(request, self.template_name, {
            'form':       form,
            'titre_page': 'Nouvelle feuille de présence',
        })

    def post(self, request):
        form = FeuillePresenceForm(request.POST, user=request.user)

        if form.is_valid():
            feuille = form.save(commit=False)
            feuille.annee_scolaire = AnneeScolaire.get_active()
            feuille.saisie_par     = request.user
            feuille.save()

            # Génère automatiquement une ligne pour chaque élève
            feuille.generer_lignes()

            nb_lignes = feuille.nb_total
            messages.success(
                request,
                f"Feuille créée pour {feuille.classe}. "
                f"{nb_lignes} élève(s) à pointer."
            )

            # Redirige vers la page de pointage
            return redirect('presences:pointage', pk=feuille.pk)

        return render(request, self.template_name, {
            'form': form,
            'titre_page': 'Nouvelle feuille de présence',
        })


# ============================================================
#  VUE 3 : Pointage (cœur du module)
# ============================================================
class PointageView(EnseignantOuPlusMixin, View):
    """
    La page de pointage : affiche tous les élèves de la classe
    avec un formulaire pour changer leur statut.

    C'est la vue la plus importante du module.

    FONCTIONNEMENT :
    ─────────────────
    GET  → affiche le formset avec tous les élèves
    POST → sauvegarde tous les statuts en une seule fois
           (grâce au formset)
    """

    template_name = 'presences/pointage.html'

    def get(self, request, pk):
        feuille = get_object_or_404(
            FeuillePresence.objects.select_related(
                'classe__niveau', 'creneau__matiere',
                'enseignant__user', 'annee_scolaire'
            ),
            pk=pk
        )

        # Si la feuille est verrouillée → on ne peut plus pointer
        if feuille.statut == 'verrouilee':
            messages.warning(request, "Cette feuille est verrouillée et ne peut plus être modifiée.")
            return redirect('presences:detail', pk=pk)

        # Crée le formset avec les lignes de cette feuille
        # ordonnées par nom d'élève
        formset = PointageFormSet(
            queryset=feuille.lignes.select_related('eleve').order_by(
                'eleve__nom', 'eleve__prenom'
            )
        )

        return render(request, self.template_name, {
            'feuille':    feuille,
            'formset':    formset,
            'titre_page': f'Pointage — {feuille.classe} — {feuille.date.strftime("%d/%m/%Y")}',
        })

    def post(self, request, pk):
        feuille = get_object_or_404(FeuillePresence, pk=pk)

        if feuille.statut == 'verrouilee':
            messages.error(request, "Impossible : cette feuille est verrouillée.")
            return redirect('presences:detail', pk=pk)

        formset = PointageFormSet(
            request.POST,
            queryset=feuille.lignes.select_related('eleve').order_by(
                'eleve__nom', 'eleve__prenom'
            )
        )

        if formset.is_valid():
            formset.save()
            # ↑ Sauvegarde TOUTES les lignes du formset en une fois

            # Compte les absents pour le message
            nb_absents = feuille.nb_absents
            nb_retards = feuille.nb_retards

            messages.success(
                request,
                f"Pointage enregistré ✓ — "
                f"{feuille.nb_presents} présent(s), "
                f"{nb_absents} absent(s), "
                f"{nb_retards} retard(s)."
            )

            # Option : valider la feuille
            if 'valider' in request.POST:
                feuille.statut = 'validee'
                feuille.save()
                messages.info(request, "La feuille a été validée.")

            return redirect('presences:detail', pk=feuille.pk)

        # Formset invalide → réafficher avec les erreurs
        messages.error(request, "Erreur lors de la sauvegarde. Vérifiez les données.")
        return render(request, self.template_name, {
            'feuille': feuille,
            'formset': formset,
        })


# ============================================================
#  VUE 4 : Détail d'une feuille de présence
# ============================================================
class FeuilleDetailView(EnseignantOuPlusMixin, DetailView):
    """Affiche le résumé d'une feuille de présence"""

    model               = FeuillePresence
    template_name       = 'presences/detail_feuille.html'
    context_object_name = 'feuille'

    def get_queryset(self):
        return FeuillePresence.objects.select_related(
            'classe__niveau', 'creneau__matiere',
            'enseignant__user', 'saisie_par'
        )

    def get_context_data(self, **kwargs):
        ctx     = super().get_context_data(**kwargs)
        feuille = self.object

        # Lignes groupées par statut pour l'affichage
        ctx['presents']        = feuille.lignes.filter(statut='present').select_related('eleve')
        ctx['absents']         = feuille.lignes.filter(statut__in=['absent','absent_justifie']).select_related('eleve','justification')
        ctx['retards']         = feuille.lignes.filter(statut='retard').select_related('eleve')
        ctx['titre_page']      = f'Feuille du {feuille.date.strftime("%d/%m/%Y")} — {feuille.classe}'

        return ctx

    def post(self, request, *args, **kwargs):
        """Verrouiller / déverrouiller la feuille"""
        feuille = self.get_object()
        action  = request.POST.get('action')

        if action == 'verrouiller':
            feuille.statut = 'verrouilee'
            feuille.save()
            messages.success(request, "Feuille verrouillée. Elle ne peut plus être modifiée.")
        elif action == 'deverrouiller' and request.user.peut_gerer_paie:
            feuille.statut = 'validee'
            feuille.save()
            messages.info(request, "Feuille déverrouillée.")

        return redirect('presences:detail', pk=feuille.pk)


# ============================================================
#  VUE 5 : Liste des feuilles
# ============================================================
class FeuilleListView(EnseignantOuPlusMixin, ListView):
    """Liste de toutes les feuilles de présence"""

    model               = FeuillePresence
    template_name       = 'presences/liste_feuilles.html'
    context_object_name = 'feuilles'
    paginate_by         = 20

    def get_queryset(self):
        annee = AnneeScolaire.get_active()
        qs = FeuillePresence.objects.filter(
            annee_scolaire=annee
        ).select_related(
            'classe__niveau', 'creneau__matiere', 'enseignant__user'
        ).order_by('-date')

        # Filtre par classe si demandé
        classe_id = self.request.GET.get('classe')
        if classe_id:
            qs = qs.filter(classe_id=classe_id)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Feuilles de présence'
        return ctx


# ============================================================
#  VUE 6 : Rapport d'absentéisme
# ============================================================
class RapportAbsentéismeView(AdminOuCenseurMixin, View):
    """
    Rapport listant les élèves avec le plus d'absences.
    Filtrable par classe, période, type d'absence.
    """

    template_name = 'presences/rapport.html'

    def get(self, request):
        form  = FiltreAbsenceForm(request.GET or None)
        annee = AnneeScolaire.get_active()

        # Base : toutes les absences de l'année
        qs = LignePresence.objects.filter(
            feuille__annee_scolaire=annee,
            statut__in=['absent', 'absent_justifie', 'retard']
        ).select_related(
            'eleve', 'feuille__classe__niveau',
            'feuille__creneau__matiere'
        )

        if form.is_valid():
            # Filtre par classe
            classe = form.cleaned_data.get('classe')
            if classe:
                qs = qs.filter(feuille__classe=classe)

            # Filtre par dates
            date_debut = form.cleaned_data.get('date_debut')
            date_fin   = form.cleaned_data.get('date_fin')
            if date_debut:
                qs = qs.filter(feuille__date__gte=date_debut)
            if date_fin:
                qs = qs.filter(feuille__date__lte=date_fin)

            # Filtre par statut
            statut = form.cleaned_data.get('statut')
            if statut:
                qs = qs.filter(statut=statut)

        # Classement des élèves par nombre d'absences
        # annotate() ajoute un champ calculé "nb_absences" à chaque élève
        eleves_absences = Eleve.objects.filter(
            lignes_presence__in=qs
        ).annotate(
            nb_absences=Count('lignes_presence')
        ).order_by('-nb_absences')[:50]
        # ↑ [:50] → top 50 élèves les plus absents

        return render(request, self.template_name, {
            'form':             form,
            'eleves_absences':  eleves_absences,
            'total_absences':   qs.count(),
            'titre_page':       'Rapport d\'absentéisme',
        })


# ============================================================
#  VUE 7 : Soumettre une justification
# ============================================================
class JustificationCreateView(ToutLeMondeMixin, View):
    """
    Permet à un parent (ou censeur) de soumettre
    une justification pour une absence.
    """

    template_name = 'presences/justification_form.html'

    def get(self, request, ligne_pk):
        ligne = get_object_or_404(LignePresence, pk=ligne_pk)

        # Vérifier qu'il s'agit bien d'une absence
        if not ligne.est_absent:
            messages.warning(request, "Cet élève n'est pas absent.")
            return redirect('presences:dashboard')

        # Vérifier qu'une justification n'existe pas déjà
        if hasattr(ligne, 'justification'):
            messages.info(request, "Une justification a déjà été soumise.")
            return redirect('presences:dashboard')

        form = JustificationForm()
        return render(request, self.template_name, {
            'form':       form,
            'ligne':      ligne,
            'titre_page': f'Justifier l\'absence de {ligne.eleve.nom_complet}',
        })

    def post(self, request, ligne_pk):
        ligne = get_object_or_404(LignePresence, pk=ligne_pk)
        form  = JustificationForm(request.POST, request.FILES)
        # ↑ request.FILES : nécessaire pour recevoir les fichiers uploadés

        if form.is_valid():
            justification = form.save(commit=False)
            justification.ligne_presence = ligne
            justification.save()

            messages.success(
                request,
                f"Justification soumise pour {ligne.eleve.nom_complet}. "
                "Elle sera examinée par l'administration."
            )
            return redirect('presences:dashboard')

        return render(request, self.template_name, {
            'form': form, 'ligne': ligne
        })


# ============================================================
#  VUE 8 : Traiter une justification (admin/censeur)
# ============================================================
class JustificationTraiterView(AdminOuCenseurMixin, View):
    """Accepter ou refuser une justification d'absence"""

    template_name = 'presences/traiter_justification.html'

    def get(self, request, pk):
        justification = get_object_or_404(
            Justification.objects.select_related(
                'ligne_presence__eleve',
                'ligne_presence__feuille__classe'
            ),
            pk=pk
        )
        form = TraitementJustificationForm(instance=justification)
        return render(request, self.template_name, {
            'justification': justification,
            'form':          form,
            'titre_page':    'Traiter une justification',
        })

    def post(self, request, pk):
        justification = get_object_or_404(Justification, pk=pk)
        form = TraitementJustificationForm(request.POST, instance=justification)

        if form.is_valid():
            statut = form.cleaned_data['statut']
            if statut == 'acceptee':
                justification.accepter(request.user)
                messages.success(request, "Justification acceptée. L'absence est maintenant justifiée.")
            else:
                commentaire = form.cleaned_data.get('commentaire_admin', '')
                justification.refuser(request.user, commentaire)
                messages.warning(request, "Justification refusée.")

            return redirect('presences:justifications')

        return render(request, self.template_name, {
            'justification': justification, 'form': form
        })


# ============================================================
#  VUE 9 : Liste des justifications en attente
# ============================================================
class JustificationListView(AdminOuCenseurMixin, ListView):
    model               = Justification
    template_name       = 'presences/justifications.html'
    context_object_name = 'justifications'

    def get_queryset(self):
        return Justification.objects.select_related(
            'ligne_presence__eleve',
            'ligne_presence__feuille__classe__niveau',
            'traitee_par'
        ).order_by('statut', '-date_soumission')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']    = 'Justifications d\'absence'
        ctx['nb_en_attente'] = self.get_queryset().filter(statut='en_attente').count()
        return ctx
