# ============================================================
#  apps/bibliotheque/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.db.models import Q
from django.utils import timezone

from .models import Ouvrage, Pret, Document, CategorieOuvrage
from .forms import OuvrageForm, PretForm, DocumentForm
from apps.core.permissions import AdminOuCenseurMixin, ToutLeMondeMixin, EnseignantOuPlusMixin


class BibliothequeView(ToutLeMondeMixin, View):
    """Page d'accueil de la bibliothèque"""
    template_name = 'bibliotheque/accueil.html'

    def get(self, request):
        q        = request.GET.get('q', '')
        ouvrages = Ouvrage.objects.select_related('categorie').order_by('titre')
        if q:
            ouvrages = ouvrages.filter(
                Q(titre__icontains=q) | Q(auteur__icontains=q) | Q(isbn__icontains=q)
            )

        stats = {
            'nb_ouvrages':    Ouvrage.objects.count(),
            'nb_en_pret':     Pret.objects.filter(statut='en_cours').count(),
            'nb_en_retard':   Pret.objects.filter(statut='en_cours', date_retour_prevue__lt=timezone.now().date()).count(),
            'nb_documents':   Document.objects.count(),
        }

        return render(request, self.template_name, {
            'ouvrages':   ouvrages[:20],
            'stats':      stats,
            'q':          q,
            'titre_page': 'Bibliothèque',
        })


class OuvrageListView(ToutLeMondeMixin, ListView):
    model               = Ouvrage
    template_name       = 'bibliotheque/ouvrages.html'
    context_object_name = 'ouvrages'
    paginate_by         = 20

    def get_queryset(self):
        qs = Ouvrage.objects.select_related('categorie').order_by('titre')
        q  = self.request.GET.get('q')
        if q:
            qs = qs.filter(Q(titre__icontains=q) | Q(auteur__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']  = 'Catalogue des ouvrages'
        ctx['categories']  = CategorieOuvrage.objects.all()
        ctx['q']           = self.request.GET.get('q', '')
        return ctx


class OuvrageCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Ouvrage
    form_class    = OuvrageForm
    template_name = 'bibliotheque/ouvrage_form.html'
    success_url   = reverse_lazy('bibliotheque:ouvrages')

    def form_valid(self, form):
        messages.success(self.request, f"Ouvrage « {form.instance.titre} » ajouté.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Ajouter un ouvrage'
        return ctx


class PretListView(EnseignantOuPlusMixin, ListView):
    model               = Pret
    template_name       = 'bibliotheque/prets.html'
    context_object_name = 'prets'
    paginate_by         = 25

    def get_queryset(self):
        qs = Pret.objects.select_related(
            'ouvrage', 'eleve', 'enseignant__user'
        ).order_by('-date_pret')
        statut = self.request.GET.get('statut', 'en_cours')
        if statut:
            qs = qs.filter(statut=statut)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page']    = 'Prêts en cours'
        ctx['nb_en_retard']  = Pret.objects.filter(
            statut='en_cours',
            date_retour_prevue__lt=timezone.now().date()
        ).count()
        ctx['statut_filtre'] = self.request.GET.get('statut', 'en_cours')
        return ctx


class PretCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Pret
    form_class    = PretForm
    template_name = 'bibliotheque/pret_form.html'
    success_url   = reverse_lazy('bibliotheque:prets')

    def form_valid(self, form):
        form.instance.gere_par = self.request.user
        messages.success(self.request, f"Prêt enregistré pour « {form.instance.ouvrage.titre} ».")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Nouveau prêt'
        return ctx


class RendreOuvrageView(EnseignantOuPlusMixin, View):
    """Enregistre le retour d'un ouvrage"""
    def post(self, request, pk):
        pret = get_object_or_404(Pret, pk=pk, statut='en_cours')
        pret.rendre()
        messages.success(request, f"Retour de « {pret.ouvrage.titre} » enregistré.")
        return redirect('bibliotheque:prets')


class DocumentListView(ToutLeMondeMixin, ListView):
    model               = Document
    template_name       = 'bibliotheque/documents.html'
    context_object_name = 'documents'
    paginate_by         = 20

    def get_queryset(self):
        qs = Document.objects.select_related('matiere', 'niveau', 'auteur')
        matiere = self.request.GET.get('matiere')
        niveau  = self.request.GET.get('niveau')
        if matiere: qs = qs.filter(matiere_id=matiere)
        if niveau:  qs = qs.filter(niveau_id=niveau)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from apps.emploi_du_temps.models import Matiere
        from apps.eleves.models import Niveau
        ctx['titre_page'] = 'Ressources pédagogiques'
        ctx['matieres']   = Matiere.objects.all()
        ctx['niveaux']    = Niveau.objects.all()
        return ctx


class DocumentCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Document
    form_class    = DocumentForm
    template_name = 'bibliotheque/document_form.html'
    success_url   = reverse_lazy('bibliotheque:documents')

    def form_valid(self, form):
        form.instance.auteur = self.request.user
        messages.success(self.request, f"Document « {form.instance.titre} » déposé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Déposer un document'
        return ctx
