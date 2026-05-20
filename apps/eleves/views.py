# ============================================================
#  apps/eleves/views.py
#  Les vues de l'app élèves
#
#  QU'EST-CE QU'UNE VUE DJANGO ?
#  ──────────────────────────────
#  Une vue = une fonction ou classe Python qui :
#  1. Reçoit une requête HTTP (GET ou POST)
#  2. Fait ce qu'il faut (lire la BDD, traiter un formulaire...)
#  3. Retourne une réponse HTTP (page HTML, JSON, PDF, redirect...)
#
#  On utilise les VUES BASÉES SUR DES CLASSES (CBV) car elles
#  fournissent beaucoup de comportements prêts à l'emploi :
#  • ListView    → affiche une liste d'objets
#  • DetailView  → affiche le détail d'un objet
#  • CreateView  → formulaire de création
#  • UpdateView  → formulaire de modification
#  • DeleteView  → confirmation + suppression
#
#  CYCLE D'UNE REQUÊTE :
#  Navigateur → urls.py → view → template → Navigateur
# ============================================================

from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView, View
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count
from django.http import JsonResponse

from .models import Eleve, Tuteur, Inscription, Classe, Niveau, LienFamilial
from .forms import EleveForm, TuteurForm, InscriptionForm, RechercheEleveForm, LienFamilialForm
from apps.core.permissions import (
    AdminOuCenseurMixin, EnseignantOuPlusMixin, ToutLeMondeMixin
)
from apps.core.models import AnneeScolaire


# ============================================================
#  VUE 1 : LISTE DES ÉLÈVES
# ============================================================
class EleveListView(EnseignantOuPlusMixin, ListView):
    """
    Affiche la liste de tous les élèves avec filtres et recherche.

    ListView fournit automatiquement :
    - La récupération de tous les objets du modèle
    - La pagination
    - L'envoi au template via la variable 'object_list'
    """

    model = Eleve
    # ↑ Quel modèle cette vue affiche-t-elle ?

    template_name = 'eleves/liste.html'
    # ↑ Quel fichier HTML utiliser ?
    #   Django cherche dans : templates/eleves/liste.html

    context_object_name = 'eleves'
    # ↑ Nom de la variable dans le template (au lieu de 'object_list')
    #   Dans le template : {% for eleve in eleves %}

    paginate_by = 25
    # ↑ Nombre d'élèves par page (pagination automatique)

    def get_queryset(self):
        """
        get_queryset() définit QUELS objets afficher.
        Par défaut, ListView affiche TOUS les objets.
        Ici, on ajoute des filtres selon les paramètres de l'URL.

        Exemple d'URL avec filtres :
        /eleves/?q=kaboré&classe=3&statut=actif&sexe=M
        """
        # On commence avec tous les élèves, en optimisant les requêtes SQL
        queryset = Eleve.objects.select_related(
            # ↑ select_related charge les objets liés en 1 seule requête SQL
            #   au lieu de faire une requête par élève (très important !)
        ).prefetch_related(
            'inscriptions__classe__niveau',
            # ↑ prefetch_related charge les relations ManyToMany/inversées
            'tuteurs',
        ).all()

        # -- Récupération des paramètres de l'URL --
        # request.GET est un dictionnaire des paramètres de l'URL
        self.form = RechercheEleveForm(self.request.GET)

        if self.form.is_valid():
            # -- Filtre par texte (nom, prénom, matricule) --
            q = self.form.cleaned_data.get('q')
            if q:
                queryset = queryset.filter(
                    # Q() permet de combiner des conditions avec OR
                    Q(nom__icontains=q) |
                    # ↑ icontains = contient (insensible à la casse)
                    Q(prenom__icontains=q) |
                    Q(matricule__icontains=q)
                )

            # -- Filtre par classe --
            classe = self.form.cleaned_data.get('classe')
            if classe:
                annee_active = AnneeScolaire.get_active()
                queryset = queryset.filter(
                    inscriptions__classe=classe,
                    inscriptions__annee_scolaire=annee_active,
                    inscriptions__actif=True,
                )

            # -- Filtre par statut --
            statut = self.form.cleaned_data.get('statut')
            if statut:
                queryset = queryset.filter(statut=statut)

            # -- Filtre par sexe --
            sexe = self.form.cleaned_data.get('sexe')
            if sexe:
                queryset = queryset.filter(sexe=sexe)

        return queryset.distinct()
        # ↑ distinct() évite les doublons qui peuvent apparaître
        #   avec les jointures (filter sur les inscriptions)

    def get_context_data(self, **kwargs):
        """
        get_context_data() ajoute des variables au template.
        Ce qu'on envoie ici est accessible dans le HTML.

        'context' est un dictionnaire :
            {'eleves': [...], 'form': <form>, ...}
        """
        context = super().get_context_data(**kwargs)
        # ↑ super().get_context_data() remplit 'object_list', 'page_obj', etc.

        context['form']            = self.form
        context['total_eleves']    = Eleve.objects.filter(statut='actif').count()
        context['annee_active']    = AnneeScolaire.get_active()
        context['titre_page']      = 'Liste des élèves'

        return context


# ============================================================
#  VUE 2 : FICHE DÉTAIL D'UN ÉLÈVE
# ============================================================
class EleveDetailView(EnseignantOuPlusMixin, DetailView):
    """
    Affiche la fiche complète d'un élève.

    DetailView récupère automatiquement l'élève par son 'pk'
    (Primary Key = l'identifiant en BDD).

    URL : /eleves/<pk>/  → ex: /eleves/42/
    """

    model = Eleve
    template_name = 'eleves/detail.html'
    context_object_name = 'eleve'

    def get_object(self):
        """
        Récupère l'élève et optimise les requêtes SQL.
        get_object() est appelé par DetailView pour récupérer l'objet.
        """
        return get_object_or_404(
            # ↑ get_object_or_404 : si l'élève n'existe pas,
            #   affiche une page d'erreur 404 au lieu de planter
            Eleve.objects.select_related(
                'user',
            ).prefetch_related(
                'liens_familiaux__tuteur',
                'inscriptions__classe__niveau',
                'inscriptions__annee_scolaire',
            ),
            pk=self.kwargs['pk']
            # ↑ self.kwargs['pk'] = l'identifiant dans l'URL (/eleves/42/)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        eleve = self.object
        # ↑ self.object = l'élève récupéré par get_object()

        # Inscription de l'année en cours
        annee_active = AnneeScolaire.get_active()
        inscription_actuelle = None
        if annee_active:
            inscription_actuelle = eleve.inscriptions.filter(
                annee_scolaire=annee_active,
                actif=True
            ).first()

        context['inscription_actuelle'] = inscription_actuelle
        context['annee_active']         = annee_active
        context['titre_page']           = f'Fiche élève — {eleve.nom_complet}'

        return context


# ============================================================
#  VUE 3 : CRÉATION D'UN ÉLÈVE
# ============================================================
class EleveCreateView(AdminOuCenseurMixin, CreateView):
    """
    Affiche le formulaire de création et crée l'élève.

    CreateView gère automatiquement :
    - GET  → affiche le formulaire vide
    - POST → valide les données et crée l'objet si valide

    Pour un débutant : imagine un guichet.
    - GET  = le guichetier vous tend le formulaire vierge
    - POST = vous rendez le formulaire rempli, il le traite
    """

    model         = Eleve
    form_class    = EleveForm
    # ↑ form_class : quel formulaire utiliser ?
    template_name = 'eleves/formulaire.html'
    success_url   = reverse_lazy('eleves:liste')
    # ↑ reverse_lazy : URL vers laquelle rediriger APRÈS la création
    #   reverse_lazy (pas reverse) car évalué au démarrage de Django

    def form_valid(self, form):
        """
        form_valid() est appelé si le formulaire est valide.
        C'est ici qu'on peut faire des choses AVANT la sauvegarde.
        """
        # On sauvegarde l'élève sans commit pour pouvoir le modifier
        eleve = form.save(commit=False)
        # ↑ commit=False : crée l'objet Python mais ne l'enregistre
        #   pas encore en BDD — utile pour ajouter des données

        # Le matricule est généré automatiquement dans Eleve.save()

        eleve.save()
        # ↑ Maintenant on sauvegarde vraiment en BDD

        # Message de succès affiché en haut de la prochaine page
        messages.success(
            self.request,
            f"L'élève {eleve.nom_complet} a été créé(e) avec succès. "
            f"Matricule : {eleve.matricule}"
        )

        return super().form_valid(form)
        # ↑ super().form_valid() redirige vers success_url

    def form_invalid(self, form):
        """
        form_invalid() est appelé si le formulaire a des erreurs.
        On affiche un message d'erreur et on réaffiche le formulaire.
        """
        messages.error(
            self.request,
            "Le formulaire contient des erreurs. Veuillez les corriger."
        )
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titre_page']    = 'Ajouter un élève'
        context['titre_bouton']  = 'Enregistrer l\'élève'
        context['est_creation']  = True
        return context


# ============================================================
#  VUE 4 : MODIFICATION D'UN ÉLÈVE
# ============================================================
class EleveUpdateView(AdminOuCenseurMixin, UpdateView):
    """
    Affiche le formulaire pré-rempli et met à jour l'élève.

    UpdateView = comme CreateView, mais il récupère d'abord
    l'objet existant et pré-remplit le formulaire avec ses données.
    """

    model         = Eleve
    form_class    = EleveForm
    template_name = 'eleves/formulaire.html'

    def get_success_url(self):
        """Redirige vers la fiche de l'élève après modification"""
        return reverse('eleves:detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(
            self.request,
            f"La fiche de {self.object.nom_complet} a été mise à jour."
        )
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titre_page']   = f'Modifier — {self.object.nom_complet}'
        context['titre_bouton'] = 'Enregistrer les modifications'
        context['est_creation'] = False
        return context


# ============================================================
#  VUE 5 : SUPPRESSION D'UN ÉLÈVE
# ============================================================
class EleveDeleteView(AdminOuCenseurMixin, DeleteView):
    """
    Affiche une page de confirmation et supprime l'élève.

    DeleteView gère :
    - GET  → page de confirmation ("Voulez-vous vraiment supprimer ?")
    - POST → supprime l'objet et redirige
    """

    model         = Eleve
    template_name = 'eleves/confirmer_suppression.html'
    success_url   = reverse_lazy('eleves:liste')

    def form_valid(self, form):
        nom = self.object.nom_complet
        messages.warning(
            self.request,
            f"L'élève {nom} a été supprimé(e) définitivement."
        )
        return super().form_valid(form)


# ============================================================
#  VUE 6 : INSCRIPTION D'UN ÉLÈVE DANS UNE CLASSE
# ============================================================
class InscrireEleveView(AdminOuCenseurMixin, View):
    """
    Inscrit un élève dans une classe pour l'année scolaire active.

    On utilise View (vue générique de base) car on a besoin de
    gérer GET et POST différemment avec plus de contrôle.
    """

    template_name = 'eleves/inscription.html'

    def get(self, request, pk):
        """
        GET : affiche le formulaire d'inscription.
        'pk' = identifiant de l'élève dans l'URL.
        """
        eleve = get_object_or_404(Eleve, pk=pk)
        form  = InscriptionForm()

        return render(request, self.template_name, {
            'eleve': eleve,
            'form':  form,
            'titre_page': f'Inscrire {eleve.nom_complet}',
        })
        # ↑ render() : combine template + contexte → page HTML

    def post(self, request, pk):
        """
        POST : traite le formulaire d'inscription soumis.
        """
        eleve = get_object_or_404(Eleve, pk=pk)
        form  = InscriptionForm(request.POST)
        # ↑ On passe request.POST pour pré-remplir le formulaire
        #   avec les données envoyées par le navigateur

        if form.is_valid():
            # Les données sont correctes → on crée l'inscription
            inscription = form.save(commit=False)
            inscription.eleve = eleve
            # ↑ On associe l'inscription à cet élève

            # Vérifie si l'élève est déjà inscrit cette année
            annee = inscription.annee_scolaire
            if Inscription.objects.filter(
                eleve=eleve, annee_scolaire=annee
            ).exists():
                messages.error(
                    request,
                    f"{eleve.nom_complet} est déjà inscrit(e) "
                    f"pour l'année {annee}."
                )
                return render(request, self.template_name, {
                    'eleve': eleve, 'form': form
                })

            inscription.save()
            messages.success(
                request,
                f"{eleve.nom_complet} a été inscrit(e) en "
                f"{inscription.classe} pour {annee}."
            )
            return redirect('eleves:detail', pk=eleve.pk)

        # Formulaire invalide → on réaffiche avec les erreurs
        return render(request, self.template_name, {
            'eleve': eleve,
            'form':  form,
            'titre_page': f'Inscrire {eleve.nom_complet}',
        })


# ============================================================
#  VUE 7 : AJOUT D'UN TUTEUR
# ============================================================
class AjouterTuteurView(AdminOuCenseurMixin, View):
    """Ajoute un tuteur à un élève"""

    template_name = 'eleves/ajouter_tuteur.html'

    def get(self, request, pk):
        eleve      = get_object_or_404(Eleve, pk=pk)
        form_tuteur = TuteurForm()
        form_lien   = LienFamilialForm()

        return render(request, self.template_name, {
            'eleve':      eleve,
            'form_tuteur': form_tuteur,
            'form_lien':   form_lien,
            'titre_page':  f'Ajouter un tuteur — {eleve.nom_complet}',
        })

    def post(self, request, pk):
        eleve       = get_object_or_404(Eleve, pk=pk)
        form_tuteur = TuteurForm(request.POST)
        form_lien   = LienFamilialForm(request.POST)

        if form_tuteur.is_valid() and form_lien.is_valid():
            # Crée le tuteur
            tuteur = form_tuteur.save()

            # Crée le lien familial entre élève et tuteur
            lien = form_lien.save(commit=False)
            lien.eleve  = eleve
            lien.tuteur = tuteur
            lien.save()

            messages.success(
                request,
                f"{tuteur.nom_complet} a été ajouté(e) comme tuteur "
                f"de {eleve.nom_complet}."
            )
            return redirect('eleves:detail', pk=eleve.pk)

        return render(request, self.template_name, {
            'eleve':       eleve,
            'form_tuteur': form_tuteur,
            'form_lien':   form_lien,
        })


# ============================================================
#  VUE 8 : LISTE DES CLASSES
# ============================================================
class ClasseListView(EnseignantOuPlusMixin, ListView):
    """Affiche toutes les classes de l'année active"""

    model               = Classe
    template_name       = 'eleves/classes.html'
    context_object_name = 'classes'

    def get_queryset(self):
        annee_active = AnneeScolaire.get_active()
        return Classe.objects.filter(
            annee_scolaire=annee_active
        ).select_related(
            'niveau', 'professeur_principal__user'
        ).annotate(
            # ↑ annotate() ajoute des champs calculés à chaque objet
            nombre_eleves=Count(
                'inscriptions',
                filter=Q(inscriptions__actif=True)
                # ↑ filter dans Count : compte seulement les actifs
            )
        ).order_by('niveau__ordre', 'lettre')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['annee_active'] = AnneeScolaire.get_active()
        context['titre_page']   = 'Classes'
        return context


# ============================================================
#  VUE 9 : DÉTAIL D'UNE CLASSE (liste des élèves)
# ============================================================
class ClasseDetailView(EnseignantOuPlusMixin, DetailView):
    """Affiche une classe et la liste de ses élèves"""

    model               = Classe
    template_name       = 'eleves/classe_detail.html'
    context_object_name = 'classe'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        classe  = self.object

        # Récupère les élèves inscrits dans cette classe
        inscriptions = Inscription.objects.filter(
            classe=classe, actif=True
        ).select_related(
            'eleve'
        ).order_by('eleve__nom', 'eleve__prenom')

        context['inscriptions'] = inscriptions
        context['titre_page']   = f'Classe {classe}'
        return context


# ============================================================
#  VUE 10 : API JSON — Recherche rapide d'élèves (AJAX)
# ============================================================
class EleveSearchAPIView(LoginRequiredMixin, View):
    """
    Retourne des données JSON pour la recherche en temps réel.
    Utilisé par la barre de recherche dynamique (JavaScript).

    URL : /eleves/api/recherche/?q=kaboré
    Réponse : {"eleves": [{"id": 1, "nom": "KABORÉ Ablassé", ...}]}
    """

    def get(self, request):
        q = request.GET.get('q', '').strip()

        if len(q) < 2:
            # On attend au moins 2 caractères avant de chercher
            return JsonResponse({'eleves': []})

        eleves = Eleve.objects.filter(
            Q(nom__icontains=q) |
            Q(prenom__icontains=q) |
            Q(matricule__icontains=q),
            statut='actif'
        )[:10]
        # ↑ [:10] : limite à 10 résultats (slice sur queryset)

        data = {
            'eleves': [
                {
                    'id':        e.pk,
                    'nom':       e.nom_complet,
                    'matricule': e.matricule,
                    'classe':    str(e.classe_actuelle) if e.classe_actuelle else '—',
                    'url':       reverse('eleves:detail', kwargs={'pk': e.pk}),
                }
                for e in eleves
                # ↑ List comprehension : crée une liste de dicts
            ]
        }

        return JsonResponse(data)
