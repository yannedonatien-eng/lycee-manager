# ============================================================
#  apps/notes/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.http import HttpResponse

from .models import Note, Bulletin, LigneBulletin, Periode
from .forms import (
    SaisieNotesFiltreForm, NoteForm,
    AppreciationFormSet, BulletinAppreciationForm, PeriodeForm
)
from .calculs import generer_bulletin, generer_bulletins_classe, calculer_rangs_classe
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin, ToutLeMondeMixin
from apps.core.models import AnneeScolaire
from apps.eleves.models import Eleve, Inscription, Classe


# ============================================================
#  VUE 1 : Tableau de bord des notes
# ============================================================
class NotesDashboardView(EnseignantOuPlusMixin, View):
    template_name = 'notes/dashboard.html'

    def get(self, request):
        annee          = AnneeScolaire.get_active()
        periode_active = Periode.get_active()

        # Statistiques rapides
        nb_notes = Note.objects.filter(
            periode=periode_active
        ).count() if periode_active else 0

        nb_bulletins = Bulletin.objects.filter(
            periode=periode_active
        ).count() if periode_active else 0

        periodes = Periode.objects.filter(
            annee_scolaire=annee
        ) if annee else []

        return render(request, self.template_name, {
            'periode_active': periode_active,
            'periodes':       periodes,
            'nb_notes':       nb_notes,
            'nb_bulletins':   nb_bulletins,
            'titre_page':     'Notes & Bulletins',
        })


# ============================================================
#  VUE 2 : Saisie des notes (étape 1 : choisir classe/matière)
# ============================================================
class SaisieNotesFiltreView(EnseignantOuPlusMixin, View):
    """
    Étape 1 : L'enseignant choisit la classe, la matière,
    la période et le type d'évaluation.
    Ensuite il est redirigé vers la saisie des notes élève par élève.
    """
    template_name = 'notes/filtre_saisie.html'

    def get(self, request):
        form = SaisieNotesFiltreForm(user=request.user)
        return render(request, self.template_name, {
            'form':       form,
            'titre_page': 'Saisie des notes — Étape 1',
        })

    def post(self, request):
        form = SaisieNotesFiltreForm(request.POST, user=request.user)
        if form.is_valid():
            # Stocke les paramètres dans la session pour l'étape 2
            # ↑ La session Django permet de stocker des données
            #   entre plusieurs requêtes du même utilisateur
            request.session['saisie_notes'] = {
                'classe_id':       form.cleaned_data['classe'].pk,
                'matiere_id':      form.cleaned_data['matiere'].pk,
                'periode_id':      form.cleaned_data['periode'].pk,
                'type_evaluation': form.cleaned_data['type_evaluation'],
                'date_evaluation': str(form.cleaned_data['date_evaluation']),
                'note_sur':        form.cleaned_data['note_sur'],
                'coefficient':     form.cleaned_data['coefficient'],
            }
            return redirect('notes:saisie_notes')

        return render(request, self.template_name, {'form': form})


# ============================================================
#  VUE 3 : Saisie des notes (étape 2 : notes élève par élève)
# ============================================================
class SaisieNotesView(EnseignantOuPlusMixin, View):
    """
    Étape 2 : Affiche un champ de note pour chaque élève
    de la classe sélectionnée.
    """
    template_name = 'notes/saisie.html'

    def _get_params(self, request):
        """Récupère les paramètres stockés en session"""
        params = request.session.get('saisie_notes')
        if not params:
            return None, None, None, None

        classe  = get_object_or_404(Classe,  pk=params['classe_id'])
        matiere = get_object_or_404(Classe,  pk=params['matiere_id'])  # corrigé ci-dessous
        periode = get_object_or_404(Periode, pk=params['periode_id'])

        from apps.emploi_du_temps.models import Matiere as Mat
        matiere = get_object_or_404(Mat, pk=params['matiere_id'])

        return classe, matiere, periode, params

    def get(self, request):
        classe, matiere, periode, params = self._get_params(request)
        if not params:
            messages.error(request, "Session expirée. Recommencez la saisie.")
            return redirect('notes:filtre_saisie')

        # Récupère les élèves inscrits dans la classe
        annee = AnneeScolaire.get_active()
        inscriptions = Inscription.objects.filter(
            classe=classe,
            annee_scolaire=annee,
            actif=True,
        ).select_related('eleve').order_by('eleve__nom', 'eleve__prenom')

        # Pour chaque élève, vérifie s'il a déjà une note ce jour
        eleves_data = []
        for insc in inscriptions:
            note_existante = Note.objects.filter(
                eleve=insc.eleve,
                matiere=matiere,
                periode=periode,
                type_evaluation=params['type_evaluation'],
                date_evaluation=params['date_evaluation'],
            ).first()
            eleves_data.append({
                'eleve':          insc.eleve,
                'note_existante': note_existante,
            })

        return render(request, self.template_name, {
            'classe':      classe,
            'matiere':     matiere,
            'periode':     periode,
            'params':      params,
            'eleves_data': eleves_data,
            'titre_page':  f'Saisie — {matiere.nom} — {classe}',
        })

    def post(self, request):
        classe, matiere, periode, params = self._get_params(request)
        if not params:
            return redirect('notes:filtre_saisie')

        annee = AnneeScolaire.get_active()
        inscriptions = Inscription.objects.filter(
            classe=classe,
            annee_scolaire=annee,
            actif=True,
        ).select_related('eleve')

        notes_sauvegardees = 0
        notes_ignorees     = 0

        for insc in inscriptions:
            eleve     = insc.eleve
            # Le champ de note est nommé "note_<id_eleve>" dans le formulaire HTML
            valeur_str = request.POST.get(f'note_{eleve.pk}', '').strip()

            if not valeur_str:
                # Pas de note saisie pour cet élève → on ignore
                notes_ignorees += 1
                continue

            try:
                valeur = float(valeur_str)
                if valeur < 0 or valeur > float(params['note_sur']):
                    raise ValueError("Hors limites")
            except (ValueError, TypeError):
                messages.warning(
                    request,
                    f"Note invalide pour {eleve.nom_complet} : '{valeur_str}' ignorée."
                )
                continue

            # Crée ou met à jour la note
            Note.objects.update_or_create(
                eleve=eleve,
                matiere=matiere,
                periode=periode,
                type_evaluation=params['type_evaluation'],
                date_evaluation=params['date_evaluation'],
                defaults={
                    'valeur':      valeur,
                    'note_sur':    params['note_sur'],
                    'coefficient': params['coefficient'],
                    'classe':      classe,
                    'saisie_par':  request.user,
                }
            )
            notes_sauvegardees += 1

        messages.success(
            request,
            f"{notes_sauvegardees} note(s) enregistrée(s). "
            f"{notes_ignorees} élève(s) sans note."
        )
        return redirect('notes:releve_classe', classe_pk=classe.pk)


# ============================================================
#  VUE 4 : Relevé de notes d'une classe
# ============================================================
class ReleveClasseView(EnseignantOuPlusMixin, View):
    """
    Affiche toutes les notes d'une classe pour la période active.
    Tableau : élèves en lignes, matières en colonnes.
    """
    template_name = 'notes/releve_classe.html'

    def get(self, request, classe_pk):
        classe  = get_object_or_404(Classe, pk=classe_pk)
        annee   = AnneeScolaire.get_active()
        periode = Periode.get_active()

        # Récupère les élèves
        inscriptions = Inscription.objects.filter(
            classe=classe,
            annee_scolaire=annee,
            actif=True,
        ).select_related('eleve').order_by('eleve__nom')

        # Récupère les matières avec des notes pour cette classe
        from apps.emploi_du_temps.models import Matiere
        matieres = Matiere.objects.filter(
            notes__classe=classe,
            notes__periode=periode,
        ).distinct().order_by('nom') if periode else []

        # Construit le tableau des notes
        # Structure : {eleve: {matiere: [notes...]}}
        tableau = {}
        for insc in inscriptions:
            tableau[insc.eleve] = {}
            for matiere in matieres:
                notes = Note.objects.filter(
                    eleve=insc.eleve,
                    matiere=matiere,
                    periode=periode,
                    classe=classe,
                ).order_by('date_evaluation')
                tableau[insc.eleve][matiere] = notes

        return render(request, self.template_name, {
            'classe':      classe,
            'periode':     periode,
            'matieres':    matieres,
            'tableau':     tableau,
            'titre_page':  f'Relevé de notes — {classe}',
        })


# ============================================================
#  VUE 5 : Générer les bulletins d'une classe
# ============================================================
class GenererBulletinsView(AdminOuCenseurMixin, View):
    """
    Génère les bulletins de tous les élèves d'une classe
    pour la période sélectionnée.
    """
    template_name = 'notes/generer_bulletins.html'

    def get(self, request, classe_pk):
        classe  = get_object_or_404(Classe, pk=classe_pk)
        annee   = AnneeScolaire.get_active()
        periodes = Periode.objects.filter(annee_scolaire=annee)
        return render(request, self.template_name, {
            'classe':    classe,
            'periodes':  periodes,
            'titre_page': f'Générer les bulletins — {classe}',
        })

    def post(self, request, classe_pk):
        classe    = get_object_or_404(Classe, pk=classe_pk)
        periode_pk = request.POST.get('periode')
        periode   = get_object_or_404(Periode, pk=periode_pk)

        # Lance la génération (peut prendre quelques secondes)
        resultats = generer_bulletins_classe(classe, periode)

        messages.success(
            request,
            f"Génération terminée : "
            f"{resultats['bulletins_generes']} bulletin(s) généré(s), "
            f"{resultats['sans_notes']} élève(s) sans notes."
        )
        return redirect('notes:liste_bulletins', classe_pk=classe.pk, periode_pk=periode.pk)


# ============================================================
#  VUE 6 : Liste des bulletins d'une classe
# ============================================================
class ListeBulletinsView(EnseignantOuPlusMixin, ListView):
    model               = Bulletin
    template_name       = 'notes/liste_bulletins.html'
    context_object_name = 'bulletins'

    def get_queryset(self):
        self.classe  = get_object_or_404(Classe,  pk=self.kwargs['classe_pk'])
        self.periode = get_object_or_404(Periode, pk=self.kwargs['periode_pk'])
        return Bulletin.objects.filter(
            classe=self.classe,
            periode=self.periode,
        ).select_related('eleve').order_by('rang', 'eleve__nom')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['classe']     = self.classe
        ctx['periode']    = self.periode
        ctx['titre_page'] = f'Bulletins — {self.classe} — {self.periode}'
        return ctx


# ============================================================
#  VUE 7 : Détail d'un bulletin
# ============================================================
class BulletinDetailView(EnseignantOuPlusMixin, DetailView):
    model               = Bulletin
    template_name       = 'notes/bulletin_detail.html'
    context_object_name = 'bulletin'

    def get_queryset(self):
        return Bulletin.objects.select_related(
            'eleve', 'classe__niveau', 'periode'
        ).prefetch_related('lignes__matiere')

    def get_context_data(self, **kwargs):
        ctx     = super().get_context_data(**kwargs)
        bulletin = self.object
        ctx['lignes']     = bulletin.lignes.select_related('matiere').order_by('matiere__nom')
        ctx['titre_page'] = f'Bulletin — {bulletin.eleve.nom_complet}'
        ctx['form_appreciation'] = BulletinAppreciationForm(instance=bulletin)
        return ctx

    def post(self, request, *args, **kwargs):
        """Sauvegarder l'appréciation du conseil de classe"""
        bulletin = self.get_object()
        form = BulletinAppreciationForm(request.POST, instance=bulletin)
        if form.is_valid():
            form.save()
            messages.success(request, "Appréciation enregistrée.")
        return redirect('notes:bulletin_detail', pk=bulletin.pk)


# ============================================================
#  VUE 8 : Gestion des périodes
# ============================================================
class PeriodeListView(AdminOuCenseurMixin, ListView):
    model               = Periode
    template_name       = 'notes/periodes.html'
    context_object_name = 'periodes'

    def get_queryset(self):
        annee = AnneeScolaire.get_active()
        return Periode.objects.filter(annee_scolaire=annee).order_by('numero')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Périodes'
        ctx['form']       = PeriodeForm()
        return ctx


class PeriodeCreateView(AdminOuCenseurMixin, CreateView):
    model         = Periode
    form_class    = PeriodeForm
    template_name = 'notes/periode_form.html'
    success_url   = reverse_lazy('notes:periodes')

    def form_valid(self, form):
        messages.success(self.request, f"Période « {form.instance} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter une période'
        return ctx
