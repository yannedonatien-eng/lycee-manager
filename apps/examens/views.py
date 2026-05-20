# ============================================================
#  apps/examens/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.db.models import Count, Avg
from django import forms

from .models import SessionExamen, CandidatExamen, SalleExamen, AffectationSalle
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin
from apps.core.models import AnneeScolaire
from apps.eleves.models import Inscription, Classe


class SessionForm(forms.ModelForm):
    class Meta:
        model  = SessionExamen
        fields = ['type_examen', 'serie', 'annee', 'annee_scolaire', 'libelle',
                  'date_debut', 'date_fin', 'statut', 'centre_examen', 'observations']
        widgets = {
            'type_examen':   forms.Select(attrs={'class': 'form-select'}),
            'serie':         forms.Select(attrs={'class': 'form-select'}),
            'annee':         forms.NumberInput(attrs={'class': 'form-control', 'min': '2020', 'max': '2035'}),
            'annee_scolaire':forms.Select(attrs={'class': 'form-select'}),
            'libelle':       forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: BEPC Session 2025'}),
            'date_debut':    forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin':      forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'statut':        forms.Select(attrs={'class': 'form-select'}),
            'centre_examen': forms.TextInput(attrs={'class': 'form-control'}),
            'observations':  forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ExamensDashboardView(AdminOuCenseurMixin, View):
    template_name = 'examens/dashboard.html'

    def get(self, request):
        annee    = AnneeScolaire.get_active()
        sessions = SessionExamen.objects.filter(
            annee_scolaire=annee
        ).annotate(nb=Count('candidats')).order_by('-annee', 'type_examen')

        stats = {
            'nb_sessions':  sessions.count(),
            'nb_candidats': CandidatExamen.objects.filter(
                session__annee_scolaire=annee
            ).count(),
            'nb_admis': CandidatExamen.objects.filter(
                session__annee_scolaire=annee, resultat='admis'
            ).count(),
        }

        return render(request, self.template_name, {
            'sessions':   sessions,
            'stats':      stats,
            'annee':      annee,
            'titre_page': 'Examens Officiels (BEPC / BAC)',
        })


class SessionListView(AdminOuCenseurMixin, ListView):
    model               = SessionExamen
    template_name       = 'examens/sessions.html'
    context_object_name = 'sessions'

    def get_queryset(self):
        return SessionExamen.objects.annotate(
            nb_candidats=Count('candidats')
        ).order_by('-annee', 'type_examen')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Sessions d\'examens'
        ctx['form']       = SessionForm()
        return ctx


class SessionCreateView(AdminOuCenseurMixin, CreateView):
    model         = SessionExamen
    form_class    = SessionForm
    template_name = 'examens/session_form.html'
    success_url   = reverse_lazy('examens:sessions')

    def form_valid(self, form):
        # Auto-génère le libellé si vide
        if not form.instance.libelle:
            serie = f" Série {form.instance.serie}" if form.instance.serie != 'NONE' else ''
            form.instance.libelle = f"{form.instance.get_type_examen_display()}{serie} — {form.instance.annee}"
        messages.success(self.request, f"Session « {form.instance.libelle} » créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Nouvelle session d\'examen'
        return ctx


class SessionDetailView(AdminOuCenseurMixin, DetailView):
    model               = SessionExamen
    template_name       = 'examens/session_detail.html'
    context_object_name = 'session'

    def get_context_data(self, **kwargs):
        ctx     = super().get_context_data(**kwargs)
        session = self.object
        ctx['candidats'] = session.candidats.select_related('eleve').order_by('numero_table')
        ctx['salles']    = session.salles_examen.select_related('salle').prefetch_related('surveillants__user')
        ctx['titre_page'] = str(session)

        # Statistiques
        candidats = session.candidats.all()
        ctx['stats'] = {
            'total':   candidats.count(),
            'admis':   candidats.filter(resultat='admis').count(),
            'ajournes': candidats.filter(resultat='ajourné').count(),
            'absents': candidats.filter(statut_inscription='absent').count(),
            'taux':    session.taux_reussite,
        }
        return ctx


class InscrireCandidatsView(AdminOuCenseurMixin, View):
    """
    Inscrit automatiquement les élèves d'une ou plusieurs classes
    à une session d'examen.
    """
    template_name = 'examens/inscrire_candidats.html'

    def get(self, request, session_pk):
        session = get_object_or_404(SessionExamen, pk=session_pk)
        annee   = session.annee_scolaire

        # Classes éligibles selon le type d'examen
        if session.type_examen == 'bepc':
            niveaux_cibles = ['3EME', '3ème']
        else:
            niveaux_cibles = ['TLE', 'Terminale']

        classes = Classe.objects.filter(
            annee_scolaire=annee,
            niveau__nom__in=niveaux_cibles,
        ).select_related('niveau')

        # Si pas trouvé par nom, prendre toutes les classes
        if not classes.exists():
            classes = Classe.objects.filter(annee_scolaire=annee).select_related('niveau')

        return render(request, self.template_name, {
            'session':    session,
            'classes':    classes,
            'titre_page': f'Inscrire des candidats — {session}',
        })

    def post(self, request, session_pk):
        session     = get_object_or_404(SessionExamen, pk=session_pk)
        classes_ids = request.POST.getlist('classes')
        inscrits    = 0
        ignores     = 0

        for classe_id in classes_ids:
            classe = get_object_or_404(Classe, pk=classe_id)
            inscriptions = Inscription.objects.filter(
                classe=classe,
                annee_scolaire=session.annee_scolaire,
                actif=True,
            ).select_related('eleve')

            for insc in inscriptions:
                _, cree = CandidatExamen.objects.get_or_create(
                    session=session,
                    eleve=insc.eleve,
                    defaults={'statut_inscription': 'inscrit'}
                )
                if cree:
                    inscrits += 1
                else:
                    ignores += 1

        messages.success(
            request,
            f"{inscrits} candidat(s) inscrit(s). {ignores} déjà inscrit(s)."
        )
        return redirect('examens:session_detail', pk=session.pk)


class SaisirResultatsView(AdminOuCenseurMixin, View):
    """Saisie des résultats de l'examen candidat par candidat"""
    template_name = 'examens/saisir_resultats.html'

    def get(self, request, session_pk):
        session   = get_object_or_404(SessionExamen, pk=session_pk)
        candidats = session.candidats.select_related('eleve').order_by('numero_table')
        return render(request, self.template_name, {
            'session':    session,
            'candidats':  candidats,
            'titre_page': f'Saisir les résultats — {session}',
        })

    def post(self, request, session_pk):
        session   = get_object_or_404(SessionExamen, pk=session_pk)
        candidats = session.candidats.all()
        modifies  = 0

        for candidat in candidats:
            pk      = candidat.pk
            resultat = request.POST.get(f'resultat_{pk}', '')
            moyenne  = request.POST.get(f'moyenne_{pk}', '').strip()
            mention  = request.POST.get(f'mention_{pk}', '').strip()

            if resultat:
                candidat.resultat  = resultat
                candidat.mention   = mention
                if moyenne:
                    try:
                        candidat.moyenne_examen = float(moyenne)
                    except ValueError:
                        pass
                candidat.save()
                modifies += 1

        messages.success(request, f"{modifies} résultat(s) enregistré(s).")
        return redirect('examens:session_detail', pk=session.pk)


class ConvocationsPDFView(AdminOuCenseurMixin, View):
    """Génère les convocations PDF de tous les candidats"""

    def get(self, request, session_pk):
        session   = get_object_or_404(SessionExamen, pk=session_pk)
        candidats = session.candidats.select_related(
            'eleve', 'affectation__salle__salle'
        ).order_by('numero_table')

        try:
            from django.template.loader import render_to_string
            from django.http import HttpResponse
            import weasyprint

            html = render_to_string('examens/pdf/convocations.html', {
                'session':   session,
                'candidats': candidats,
                'lycee':     None,
            }, request=request)

            pdf = weasyprint.HTML(
                string=html,
                base_url=request.build_absolute_uri('/')
            ).write_pdf()

            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = (
                f'attachment; filename="convocations_{session.type_examen}_{session.annee}.pdf"'
            )
            return response

        except ImportError:
            messages.error(request, "WeasyPrint non installé.")
            return redirect('examens:session_detail', pk=session.pk)
