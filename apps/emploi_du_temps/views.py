# ============================================================
#  apps/emploi_du_temps/views.py
# ============================================================

from django.views.generic import ListView, CreateView, UpdateView, DeleteView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse

from .models import Creneau, Matiere, Salle, CreneauHoraire
from .forms import CreneauForm, MatiereForm, SalleForm, CreneauHoraireForm, FiltreEmploiDuTempsForm
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin
from apps.core.models import AnneeScolaire
from apps.eleves.models import Classe


# ============================================================
#  VUE PRINCIPALE : Grille de l'emploi du temps
# ============================================================
class EmploiDuTempsView(EnseignantOuPlusMixin, View):
    """
    Affiche la grille hebdomadaire de l'emploi du temps
    pour une classe donnée.

    STRUCTURE DE LA GRILLE :
    ┌──────────┬────────┬────────┬──────────┬────────┬─────────┬────────┐
    │ Horaire  │ Lundi  │ Mardi  │ Mercredi │ Jeudi  │ Vendredi│ Samedi │
    ├──────────┼────────┼────────┼──────────┼────────┼─────────┼────────┤
    │ 7h30-9h30│ Maths  │ Fr..   │  SVT     │  ...   │  ...    │  ...   │
    ├──────────┼────────┼────────┼──────────┼────────┼─────────┼────────┤
    │ 9h30-11h │  ...   │ ...    │  ...     │  ...   │  ...    │  ...   │
    └──────────┴────────┴────────┴──────────┴────────┴─────────┴────────┘
    """

    template_name = 'emploi_du_temps/grille.html'

    def get(self, request):
        form         = FiltreEmploiDuTempsForm(request.GET or None)
        annee_active = AnneeScolaire.get_active()
        grille       = None
        classe       = None

        if form.is_valid():
            classe = form.cleaned_data.get('classe')

        # Si pas de classe sélectionnée, prendre la première disponible
        if not classe and annee_active:
            classe = Classe.objects.filter(
                annee_scolaire=annee_active
            ).first()

        if classe and annee_active:
            grille = self._construire_grille(classe, annee_active)

        return render(request, self.template_name, {
            'form':         form,
            'grille':       grille,
            'classe':       classe,
            'annee_active': annee_active,
            'titre_page':   'Emploi du temps',
        })

    def _construire_grille(self, classe, annee):
        """
        Construit la grille horaire sous forme de dictionnaire.

        Structure retournée :
        {
            creneau_horaire_1: {
                1: <Creneau lundi>,   # 1 = Lundi
                2: <Creneau mardi>,
                3: None,              # Pas de cours ce créneau
                ...
            },
            creneau_horaire_2: { ... },
            ...
        }

        Dans le template, on itère sur cette structure pour
        remplir le tableau HTML.
        """
        horaires = CreneauHoraire.objects.all().order_by('ordre')
        jours    = [1, 2, 3, 4, 5, 6]  # Lundi → Samedi

        # Récupère tous les créneaux de cette classe pour l'année
        creneaux_qs = Creneau.objects.filter(
            classe=classe,
            annee_scolaire=annee,
            est_actif=True,
        ).select_related('matiere', 'enseignant__user', 'salle', 'creneau_horaire')

        # Indexe les créneaux par (horaire_id, jour) pour un accès rapide
        # Au lieu de faire une requête SQL pour chaque case du tableau !
        index = {}
        for c in creneaux_qs:
            index[(c.creneau_horaire_id, c.jour)] = c

        # Construit la grille
        grille = {}
        for horaire in horaires:
            grille[horaire] = {}
            for jour in jours:
                # Récupère le créneau s'il existe, sinon None
                grille[horaire][jour] = index.get((horaire.id, jour))

        return grille


# ============================================================
#  VUE : Ajouter un créneau
# ============================================================
class CreneauCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Creneau
    form_class    = CreneauForm
    template_name = 'emploi_du_temps/creneau_form.html'
    success_url   = reverse_lazy('emploi_du_temps:grille')

    def form_valid(self, form):
        messages.success(self.request, "Créneau ajouté avec succès.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Conflit détecté ou données invalides. Vérifiez les erreurs.")
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']   = 'Ajouter un créneau'
        ctx['titre_bouton'] = 'Enregistrer'
        return ctx


# ============================================================
#  VUE : Modifier un créneau
# ============================================================
class CreneauUpdateView(EnseignantOuPlusMixin, UpdateView):
    model         = Creneau
    form_class    = CreneauForm
    template_name = 'emploi_du_temps/creneau_form.html'
    success_url   = reverse_lazy('emploi_du_temps:grille')

    def form_valid(self, form):
        messages.success(self.request, "Créneau modifié avec succès.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']   = 'Modifier un créneau'
        ctx['titre_bouton'] = 'Enregistrer les modifications'
        return ctx


# ============================================================
#  VUE : Supprimer un créneau
# ============================================================
class CreneauDeleteView(EnseignantOuPlusMixin, DeleteView):
    model         = Creneau
    template_name = 'emploi_du_temps/confirmer_suppression.html'
    success_url   = reverse_lazy('emploi_du_temps:grille')

    def form_valid(self, form):
        messages.warning(self.request, "Créneau supprimé.")
        return super().form_valid(form)


# ============================================================
#  VUE : Liste et gestion des matières
# ============================================================
class MatiereListView(AdminOuCenseurMixin, ListView):
    model               = Matiere
    template_name       = 'emploi_du_temps/matieres.html'
    context_object_name = 'matieres'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Matières'
        ctx['form']       = MatiereForm()
        return ctx


class MatiereCreateView(AdminOuCenseurMixin, CreateView):
    model         = Matiere
    form_class    = MatiereForm
    template_name = 'emploi_du_temps/matiere_form.html'
    success_url   = reverse_lazy('emploi_du_temps:matieres')

    def form_valid(self, form):
        messages.success(self.request, f"Matière « {form.instance.nom} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter une matière'
        return ctx


# ============================================================
#  VUE : Liste et gestion des salles
# ============================================================
class SalleListView(AdminOuCenseurMixin, ListView):
    model               = Salle
    template_name       = 'emploi_du_temps/salles.html'
    context_object_name = 'salles'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Salles'
        return ctx


class SalleCreateView(AdminOuCenseurMixin, CreateView):
    model         = Salle
    form_class    = SalleForm
    template_name = 'emploi_du_temps/salle_form.html'
    success_url   = reverse_lazy('emploi_du_temps:salles')

    def form_valid(self, form):
        messages.success(self.request, f"Salle « {form.instance.nom} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter une salle'
        return ctx


# ============================================================
#  VUE : Gestion des créneaux horaires
# ============================================================
class CreneauHoraireListView(AdminOuCenseurMixin, ListView):
    model               = CreneauHoraire
    template_name       = 'emploi_du_temps/horaires.html'
    context_object_name = 'horaires'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Créneaux horaires'
        ctx['form']       = CreneauHoraireForm()
        return ctx


class CreneauHoraireCreateView(AdminOuCenseurMixin, CreateView):
    model         = CreneauHoraire
    form_class    = CreneauHoraireForm
    template_name = 'emploi_du_temps/horaire_form.html'
    success_url   = reverse_lazy('emploi_du_temps:horaires')

    def form_valid(self, form):
        messages.success(self.request, f"Créneau horaire « {form.instance.nom} » créé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter un créneau horaire'
        return ctx


# ============================================================
#  VUE API : Emploi du temps en JSON (pour le portail parents)
# ============================================================
class EmploiDuTempsAPIView(EnseignantOuPlusMixin, View):
    """
    Retourne l'emploi du temps d'une classe en JSON.
    Utilisé par le portail parents et d'éventuelles apps mobiles.

    URL : /emploi-du-temps/api/?classe_id=3
    """

    def get(self, request):
        classe_id = request.GET.get('classe_id')
        if not classe_id:
            return JsonResponse({'error': 'classe_id requis'}, status=400)

        classe       = get_object_or_404(Classe, pk=classe_id)
        annee_active = AnneeScolaire.get_active()

        creneaux = Creneau.objects.filter(
            classe=classe,
            annee_scolaire=annee_active,
            est_actif=True,
        ).select_related('matiere', 'enseignant__user', 'salle', 'creneau_horaire')

        data = {
            'classe': str(classe),
            'annee':  str(annee_active),
            'creneaux': [
                {
                    'id':          c.pk,
                    'jour':        c.jour,
                    'jour_label':  c.get_jour_display(),
                    'heure_debut': c.creneau_horaire.heure_debut.strftime('%H:%M'),
                    'heure_fin':   c.creneau_horaire.heure_fin.strftime('%H:%M'),
                    'matiere':     c.matiere.nom,
                    'couleur':     c.matiere.couleur,
                    'enseignant':  c.enseignant.user.get_full_name(),
                    'salle':       c.salle.nom if c.salle else None,
                }
                for c in creneaux
            ]
        }

        return JsonResponse(data)
