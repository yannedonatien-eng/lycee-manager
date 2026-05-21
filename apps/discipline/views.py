# ============================================================
#  apps/discipline/views.py
# ============================================================

from django.views.generic import ListView, DetailView, CreateView, View
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.db.models import Count, Q
from django import forms
from django.utils import timezone

from .models import Incident, Sanction, ConvocationParent, ConseilDiscipline
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin
from apps.eleves.models import Eleve
from apps.core.models import AnneeScolaire


class IncidentForm(forms.ModelForm):
    class Meta:
        model  = Incident
        fields = ['eleve', 'type_incident', 'gravite', 'date_incident',
                  'lieu', 'description', 'temoin']
        widgets = {
            'eleve':         forms.Select(attrs={'class': 'form-select'}),
            'type_incident': forms.Select(attrs={'class': 'form-select'}),
            'gravite':       forms.Select(attrs={'class': 'form-select'}),
            'date_incident': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'lieu':          forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Salle A1, Couloir...'}),
            'description':   forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Décrivez les faits avec précision...'}),
            'temoin':        forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Noms des témoins éventuels...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['eleve'].queryset = Eleve.objects.filter(
                inscriptions__annee_scolaire=annee,
                inscriptions__actif=True,
            ).distinct().order_by('nom', 'prenom')


class SanctionForm(forms.ModelForm):
    class Meta:
        model  = Sanction
        fields = ['type_sanction', 'date_sanction', 'date_debut_exclusion',
                  'date_fin_exclusion', 'nb_jours_exclusion', 'motif',
                  'conditions_reintegration']
        widgets = {
            'type_sanction':          forms.Select(attrs={'class': 'form-select'}),
            'date_sanction':          forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_debut_exclusion':   forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin_exclusion':     forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'nb_jours_exclusion':     forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '30'}),
            'motif':                  forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'conditions_reintegration': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class ConvocationForm(forms.ModelForm):
    class Meta:
        model  = ConvocationParent
        fields = ['date_convocation', 'heure_convocation', 'motif']
        widgets = {
            'date_convocation':  forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'heure_convocation': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'motif':             forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Objet de la convocation...'}),
        }


class DisciplineDashboardView(EnseignantOuPlusMixin, View):
    template_name = 'discipline/dashboard.html'

    def get(self, request):
        annee = AnneeScolaire.get_active()

        # Incidents de l'année en cours
        incidents_annee = Incident.objects.filter(
            date_incident__gte=annee.date_debut if annee else timezone.now().date(),
        )

        stats = {
            'nb_incidents':       incidents_annee.count(),
            'nb_non_traites':     incidents_annee.filter(traite=False).count(),
            'nb_exclusions':      Sanction.objects.filter(
                type_sanction__in=['exclusion_temp', 'exclusion_def'],
                statut='appliquee',
            ).count(),
            'nb_convocations':    ConvocationParent.objects.filter(
                statut='envoyee'
            ).count(),
        }

        # Incidents récents non traités
        incidents_recents = Incident.objects.filter(
            traite=False
        ).select_related('eleve', 'signale_par').order_by('-date_incident')[:10]

        # Élèves récidivistes (plus de 2 incidents)
        recidivistes = Eleve.objects.annotate(
            nb_incidents=Count('incidents')
        ).filter(nb_incidents__gte=2).order_by('-nb_incidents')[:5]

        return render(request, self.template_name, {
            'stats':            stats,
            'incidents_recents': incidents_recents,
            'recidivistes':     recidivistes,
            'titre_page':       'Discipline & Sanctions',
        })


class IncidentListView(EnseignantOuPlusMixin, ListView):
    model               = Incident
    template_name       = 'discipline/incidents.html'
    context_object_name = 'incidents'
    paginate_by         = 20

    def get_queryset(self):
        qs = Incident.objects.select_related(
            'eleve', 'signale_par'
        ).order_by('-date_incident')

        # Filtres
        q       = self.request.GET.get('q')
        traite  = self.request.GET.get('traite')
        type_i  = self.request.GET.get('type')

        if q:
            qs = qs.filter(
                Q(eleve__nom__icontains=q) | Q(eleve__prenom__icontains=q)
            )
        if traite == '0':
            qs = qs.filter(traite=False)
        elif traite == '1':
            qs = qs.filter(traite=True)
        if type_i:
            qs = qs.filter(type_incident=type_i)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Incidents disciplinaires'
        ctx['types']      = Incident.TYPE_CHOIX
        ctx['q']          = self.request.GET.get('q', '')
        return ctx


class IncidentDetailView(EnseignantOuPlusMixin, DetailView):
    model               = Incident
    template_name       = 'discipline/incident_detail.html'
    context_object_name = 'incident'

    def get_queryset(self):
        return Incident.objects.select_related(
            'eleve', 'signale_par'
        ).prefetch_related('sanctions', 'convocations')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_sanction']    = SanctionForm()
        ctx['form_convocation'] = ConvocationForm()
        ctx['titre_page']       = f"Incident — {self.object.eleve.nom_complet}"
        # Historique des incidents de cet élève
        ctx['historique_eleve'] = Incident.objects.filter(
            eleve=self.object.eleve
        ).exclude(pk=self.object.pk).order_by('-date_incident')[:5]
        return ctx


class IncidentCreateView(EnseignantOuPlusMixin, CreateView):
    model         = Incident
    form_class    = IncidentForm
    template_name = 'discipline/incident_form.html'

    def form_valid(self, form):
        form.instance.signale_par = self.request.user
        messages.success(
            self.request,
            f"Incident signalé pour {form.instance.eleve.nom_complet}."
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('discipline:incident_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['titre_page'] = 'Signaler un incident'
        return ctx


class SanctionCreateView(AdminOuCenseurMixin, View):
    """Prononce une sanction sur un incident existant"""

    def post(self, request, incident_pk):
        incident = get_object_or_404(Incident, pk=incident_pk)
        form     = SanctionForm(request.POST)

        if form.is_valid():
            sanction = form.save(commit=False)
            sanction.incident      = incident
            sanction.prononcee_par = request.user
            sanction.save()

            # Marque l'incident comme traité
            incident.traite = True
            incident.save()

            # Envoie un SMS au parent si exclusion
            if sanction.est_exclusion:
                try:
                    from apps.communication.sms import envoyer_sms
                    lien = incident.eleve.liensfamiliaux.filter(
                        est_principal=True
                    ).first()
                    if lien and lien.tuteur and lien.tuteur.telephone:
                        msg = (
                            f"Votre enfant {incident.eleve.prenom} {incident.eleve.nom} "
                            f"fait l'objet d'une {sanction.get_type_sanction_display().lower()} "
                            f"de {sanction.nb_jours_exclusion} jour(s). "
                            f"Merci de contacter l'administration. - Direction"
                        )
                        envoyer_sms(
                            telephone=lien.tuteur.telephone,
                            message=msg,
                            eleve=incident.eleve,
                            type_sms='discipline',
                        )
                except Exception:
                    pass

            messages.success(
                request,
                f"Sanction prononcée : {sanction.get_type_sanction_display()}."
            )
        else:
            messages.error(request, "Formulaire invalide.")

        return redirect('discipline:incident_detail', pk=incident_pk)


class ConvocationCreateView(AdminOuCenseurMixin, View):
    """Crée une convocation des parents"""

    def post(self, request, incident_pk):
        incident = get_object_or_404(Incident, pk=incident_pk)
        form     = ConvocationForm(request.POST)

        if form.is_valid():
            convoc = form.save(commit=False)
            convoc.incident      = incident
            convoc.convoquee_par = request.user
            convoc.save()

            # Envoie SMS automatique au parent
            try:
                from apps.communication.sms import sms_convocation
                lien = incident.eleve.liensfamiliaux.filter(est_principal=True).first()
                if lien and lien.tuteur:
                    sms_convocation(
                        eleve=incident.eleve,
                        motif=convoc.motif,
                        date_rdv=convoc.date_convocation,
                        tuteur=lien.tuteur,
                    )
                    convoc.sms_envoye = True
                    convoc.save()
                    messages.success(request, "Convocation créée et SMS envoyé au parent.")
                else:
                    messages.success(request, "Convocation créée (pas de téléphone enregistré).")
            except Exception:
                messages.success(request, "Convocation créée.")

        return redirect('discipline:incident_detail', pk=incident_pk)


class FicheEleveView(EnseignantOuPlusMixin, View):
    """Fiche disciplinaire complète d'un élève"""
    template_name = 'discipline/fiche_eleve.html'

    def get(self, request, eleve_pk):
        eleve     = get_object_or_404(Eleve, pk=eleve_pk)
        incidents = Incident.objects.filter(
            eleve=eleve
        ).select_related('signale_par').prefetch_related('sanctions').order_by('-date_incident')

        stats = {
            'nb_incidents':  incidents.count(),
            'nb_sanctions':  Sanction.objects.filter(incident__eleve=eleve).count(),
            'nb_exclusions': Sanction.objects.filter(
                incident__eleve=eleve,
                type_sanction__in=['exclusion_temp', 'exclusion_def']
            ).count(),
            'nb_avertissements': Sanction.objects.filter(
                incident__eleve=eleve,
                type_sanction='avertissement'
            ).count(),
        }

        return render(request, self.template_name, {
            'eleve':     eleve,
            'incidents': incidents,
            'stats':     stats,
            'titre_page': f'Fiche disciplinaire — {eleve.nom_complet}',
        })
