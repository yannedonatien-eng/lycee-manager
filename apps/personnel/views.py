# ============================================================
#  apps/personnel/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count
from django.contrib.auth.hashers import make_password

from .models import Enseignant, PersonnelAdmin, Contrat, CongeAbsence, Categorie
from .forms import (
    EnseignantForm, PersonnelAdminForm,
    ContratForm, CongeAbsenceForm, CategorieForm
)
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin
from apps.core.models import User


# ============================================================
#  VUE 1 : Tableau de bord du personnel
# ============================================================
class PersonnelDashboardView(AdminOuCenseurMixin, View):
    template_name = 'personnel/dashboard.html'

    def get(self, request):
        stats = {
            'nb_enseignants':    Enseignant.objects.filter(statut='actif').count(),
            'nb_admin':          PersonnelAdmin.objects.filter(statut='actif').count(),
            'conges_en_attente': CongeAbsence.objects.filter(statut='en_attente').count(),
            'contrats_expirant': Contrat.objects.filter(
                statut='actif',
                date_fin__isnull=False,
            ).count(),
        }
        # Derniers membres du personnel ajoutés
        derniers_enseignants = Enseignant.objects.select_related(
            'user', 'categorie'
        ).order_by('-created_at')[:5]

        return render(request, self.template_name, {
            'stats':               stats,
            'derniers_enseignants': derniers_enseignants,
            'titre_page':          'Gestion du personnel',
        })


# ============================================================
#  VUES ENSEIGNANTS
# ============================================================
class EnseignantListView(AdminOuCenseurMixin, ListView):
    model               = Enseignant
    template_name       = 'personnel/enseignants.html'
    context_object_name = 'enseignants'
    paginate_by         = 20

    def get_queryset(self):
        qs = Enseignant.objects.select_related(
            'user', 'categorie'
        ).order_by('user__last_name', 'user__first_name')

        # Recherche par nom
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(
                Q(user__last_name__icontains=q) |
                Q(user__first_name__icontains=q) |
                Q(matricule__icontains=q) |
                Q(specialite__icontains=q)
            )

        # Filtre par statut
        statut = self.request.GET.get('statut')
        if statut:
            qs = qs.filter(statut=statut)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']      = 'Enseignants'
        ctx['statuts']         = Enseignant.STATUT_CHOIX
        ctx['statut_filtre']   = self.request.GET.get('statut', '')
        ctx['q']               = self.request.GET.get('q', '')
        return ctx


class EnseignantDetailView(AdminOuCenseurMixin, DetailView):
    model               = Enseignant
    template_name       = 'personnel/enseignant_detail.html'
    context_object_name = 'enseignant'

    def get_queryset(self):
        return Enseignant.objects.select_related(
            'user', 'categorie'
        ).prefetch_related('contrats', 'conges', 'creneaux__matiere')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ens = self.object
        ctx['contrat_actif']  = ens.contrats.filter(statut='actif').first()
        ctx['conges_recents'] = ens.conges.order_by('-date_debut')[:5]
        ctx['form_contrat']   = ContratForm()
        ctx['form_conge']     = CongeAbsenceForm()
        ctx['titre_page']     = f'Fiche — {ens.nom_complet}'
        return ctx


class EnseignantCreateView(AdminOuCenseurMixin, View):
    """
    Création d'un enseignant en 2 temps :
    1. Crée le compte User
    2. Crée le profil Enseignant lié
    """
    template_name = 'personnel/enseignant_form.html'

    def get(self, request):
        form = EnseignantForm()
        return render(request, self.template_name, {
            'form':       form,
            'titre_page': 'Ajouter un enseignant',
            'titre_bouton': 'Enregistrer',
        })

    def post(self, request):
        form = EnseignantForm(request.POST, request.FILES)
        if form.is_valid():
            # -- Étape 1 : créer le compte User --
            # On génère un username à partir du nom
            last_name  = form.cleaned_data['last_name']
            first_name = form.cleaned_data['first_name']
            base_username = f"{first_name[0].lower()}.{last_name.lower()}"
            # Si le username existe déjà, on ajoute un numéro
            username  = base_username
            compteur  = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{compteur}"
                compteur += 1

            user = User.objects.create(
                username=username,
                first_name=first_name,
                last_name=last_name,
                email=form.cleaned_data.get('email', ''),
                telephone=form.cleaned_data.get('telephone', ''),
                role='enseignant',
                # Mot de passe temporaire = matricule (sera changé)
                password=make_password('TempPass@2024'),
            )

            # -- Étape 2 : créer le profil Enseignant --
            enseignant      = form.save(commit=False)
            enseignant.user = user
            enseignant.save()

            messages.success(
                request,
                f"Enseignant {enseignant.nom_complet} créé. "
                f"Identifiant : {username} | "
                f"Mot de passe temporaire : TempPass@2024"
            )
            return redirect('personnel:enseignant_detail', pk=enseignant.pk)

        return render(request, self.template_name, {
            'form': form,
            'titre_page': 'Ajouter un enseignant',
        })


class EnseignantUpdateView(AdminOuCenseurMixin, View):
    """Modification d'un enseignant"""
    template_name = 'personnel/enseignant_form.html'

    def get(self, request, pk):
        enseignant = get_object_or_404(Enseignant, pk=pk)
        # Pré-remplir les champs User dans le formulaire
        initial = {
            'first_name': enseignant.user.first_name,
            'last_name':  enseignant.user.last_name,
            'email':      enseignant.user.email,
            'telephone':  enseignant.user.telephone,
        }
        form = EnseignantForm(instance=enseignant, initial=initial)
        return render(request, self.template_name, {
            'form':         form,
            'enseignant':   enseignant,
            'titre_page':   f'Modifier — {enseignant.nom_complet}',
            'titre_bouton': 'Enregistrer les modifications',
        })

    def post(self, request, pk):
        enseignant = get_object_or_404(Enseignant, pk=pk)
        form = EnseignantForm(request.POST, request.FILES, instance=enseignant)
        if form.is_valid():
            # Mise à jour du compte User
            user = enseignant.user
            user.first_name = form.cleaned_data['first_name']
            user.last_name  = form.cleaned_data['last_name']
            user.email      = form.cleaned_data.get('email', '')
            user.telephone  = form.cleaned_data.get('telephone', '')
            user.save()

            form.save()
            messages.success(request, f"Fiche de {enseignant.nom_complet} mise à jour.")
            return redirect('personnel:enseignant_detail', pk=enseignant.pk)

        return render(request, self.template_name, {'form': form})


# ============================================================
#  VUES PERSONNEL ADMINISTRATIF
# ============================================================
class PersonnelAdminListView(AdminOuCenseurMixin, ListView):
    model               = PersonnelAdmin
    template_name       = 'personnel/admin_list.html'
    context_object_name = 'personnel'
    paginate_by         = 20

    def get_queryset(self):
        return PersonnelAdmin.objects.select_related(
            'user', 'categorie'
        ).order_by('user__last_name')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Personnel administratif'
        return ctx


class PersonnelAdminCreateView(AdminOuCenseurMixin, View):
    """Création d'un membre du personnel administratif"""
    template_name = 'personnel/admin_form.html'

    def get(self, request):
        form = PersonnelAdminForm()
        return render(request, self.template_name, {
            'form':         form,
            'titre_page':   'Ajouter un agent administratif',
            'titre_bouton': 'Enregistrer',
        })

    def post(self, request):
        form = PersonnelAdminForm(request.POST, request.FILES)
        if form.is_valid():
            last_name  = form.cleaned_data['last_name']
            first_name = form.cleaned_data['first_name']
            base_username = f"{first_name[0].lower()}.{last_name.lower()}"
            username = base_username
            compteur = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{compteur}"
                compteur += 1

            user = User.objects.create(
                username=username,
                first_name=first_name,
                last_name=last_name,
                email=form.cleaned_data.get('email', ''),
                telephone=form.cleaned_data.get('telephone', ''),
                role='censeur',
                password=make_password('TempPass@2024'),
            )

            agent = form.save(commit=False)
            agent.user = user
            agent.save()

            messages.success(
                request,
                f"Agent {agent.nom_complet} créé. "
                f"Identifiant : {username} | Mot de passe : TempPass@2024"
            )
            return redirect('personnel:admin_list')

        return render(request, self.template_name, {'form': form})


# ============================================================
#  VUES CONTRATS
# ============================================================
class ContratCreateView(AdminOuCenseurMixin, View):
    """Ajoute un contrat à un enseignant"""

    def post(self, request, enseignant_pk):
        enseignant = get_object_or_404(Enseignant, pk=enseignant_pk)
        form = ContratForm(request.POST, request.FILES)
        if form.is_valid():
            contrat = form.save(commit=False)
            contrat.enseignant = enseignant
            contrat.save()
            messages.success(request, f"Contrat ajouté pour {enseignant.nom_complet}.")
        else:
            messages.error(request, "Erreur dans le formulaire de contrat.")
        return redirect('personnel:enseignant_detail', pk=enseignant_pk)


# ============================================================
#  VUES CONGÉS
# ============================================================
class CongeCreateView(AdminOuCenseurMixin, View):
    """Déclare un congé pour un enseignant"""

    def post(self, request, enseignant_pk):
        enseignant = get_object_or_404(Enseignant, pk=enseignant_pk)
        form = CongeAbsenceForm(request.POST, request.FILES)
        if form.is_valid():
            conge = form.save(commit=False)
            conge.enseignant = enseignant
            conge.save()
            messages.success(request, f"Congé enregistré pour {enseignant.nom_complet}.")
        else:
            messages.error(request, "Erreur dans le formulaire de congé.")
        return redirect('personnel:enseignant_detail', pk=enseignant_pk)


class CongeTraiterView(AdminOuCenseurMixin, View):
    """Approuver ou refuser un congé"""

    def post(self, request, pk):
        conge  = get_object_or_404(CongeAbsence, pk=pk)
        action = request.POST.get('action')

        if action == 'approuver':
            conge.statut      = 'approuve'
            conge.approuve_par = request.user
            conge.save()
            messages.success(request, "Congé approuvé.")
        elif action == 'refuser':
            conge.statut = 'refuse'
            conge.save()
            messages.warning(request, "Congé refusé.")

        # Redirige vers la fiche de l'agent concerné
        if conge.enseignant:
            return redirect('personnel:enseignant_detail', pk=conge.enseignant.pk)
        return redirect('personnel:dashboard')


# ============================================================
#  VUES CATÉGORIES
# ============================================================
class CategorieListView(AdminOuCenseurMixin, ListView):
    model               = Categorie
    template_name       = 'personnel/categories.html'
    context_object_name = 'categories'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Catégories professionnelles'
        ctx['form']       = CategorieForm()
        return ctx


class CategorieCreateView(AdminOuCenseurMixin, CreateView):
    model         = Categorie
    form_class    = CategorieForm
    template_name = 'personnel/categorie_form.html'
    success_url   = reverse_lazy('personnel:categories')

    def form_valid(self, form):
        messages.success(self.request, f"Catégorie « {form.instance.nom} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter une catégorie'
        return ctx
