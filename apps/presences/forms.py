# ============================================================
#  apps/presences/forms.py
# ============================================================

from django import forms
from django.utils import timezone
from .models import FeuillePresence, LignePresence, Justification
from apps.eleves.models import Classe
from apps.core.models import AnneeScolaire


# ============================================================
#  FORMULAIRE OUVERTURE D'UNE FEUILLE DE PRÉSENCE
# ============================================================
class FeuillePresenceForm(forms.ModelForm):
    """
    Formulaire pour créer une nouvelle feuille de présence.
    L'enseignant choisit la classe, le créneau et la date.
    """

    class Meta:
        model  = FeuillePresence
        fields = ['classe', 'creneau', 'date', 'observations_generales']
        widgets = {
            'classe': forms.Select(attrs={
                'class': 'form-select'
            }),
            'creneau': forms.Select(attrs={
                'class': 'form-select'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type':  'date',
                # On met la date du jour par défaut
                'value': timezone.now().date().isoformat(),
            }),
            'observations_generales': forms.Textarea(attrs={
                'class':       'form-control',
                'rows':        2,
                'placeholder': 'Observations sur le cours...',
            }),
        }

    def __init__(self, *args, **kwargs):
        # On récupère l'utilisateur connecté depuis les kwargs
        # Pour pré-filtrer les classes selon son rôle
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        annee = AnneeScolaire.get_active()

        # Filtre les classes selon le rôle de l'utilisateur
        if self.user and hasattr(self.user, 'enseignant_profil'):
            # Si c'est un enseignant : montre seulement ses classes
            enseignant = self.user.enseignant_profil
            classes_ids = enseignant.creneaux.filter(
                annee_scolaire=annee
            ).values_list('classe_id', flat=True).distinct()
            # ↑ .values_list(..., flat=True) = liste d'IDs sans créer
            #   d'objets Python (plus rapide)
            self.fields['classe'].queryset = Classe.objects.filter(
                id__in=classes_ids
            ).select_related('niveau')
        elif annee:
            # Sinon (admin/censeur) : toutes les classes
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')

    def clean(self):
        """Vérifie qu'une feuille n'existe pas déjà pour ce trio"""
        cleaned_data = super().clean()
        classe  = cleaned_data.get('classe')
        creneau = cleaned_data.get('creneau')
        date    = cleaned_data.get('date')

        if classe and creneau and date:
            existe = FeuillePresence.objects.filter(
                classe=classe, creneau=creneau, date=date
            ).exists()
            if existe:
                raise forms.ValidationError(
                    f"Une feuille de présence existe déjà pour "
                    f"{classe} — {creneau} — le {date.strftime('%d/%m/%Y')}. "
                    "Veuillez la modifier plutôt que d'en créer une nouvelle."
                )

        return cleaned_data


# ============================================================
#  FORMULAIRE DE POINTAGE (une ligne)
# ============================================================
class LignePresenceForm(forms.ModelForm):
    """
    Formulaire pour modifier le statut d'UN élève.
    Utilisé dans le formset de pointage (voir ci-dessous).
    """

    class Meta:
        model  = LignePresence
        fields = ['statut', 'minutes_retard', 'heure_arrivee', 'observations']
        widgets = {
            'statut': forms.Select(attrs={
                'class': 'form-select form-select-sm',
                # ↑ form-select-sm = version petite de la liste déroulante
            }),
            'minutes_retard': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm',
                'min':   '0',
                'max':   '120',
                'style': 'width: 80px',
            }),
            'heure_arrivee': forms.TimeInput(attrs={
                'class': 'form-control form-control-sm',
                'type':  'time',
                'style': 'width: 120px',
            }),
            'observations': forms.TextInput(attrs={
                'class':       'form-control form-control-sm',
                'placeholder': 'Observation...',
            }),
        }


# ============================================================
#  FORMSET DE POINTAGE (toutes les lignes d'une feuille)
# ============================================================
#
#  Un Formset = un ensemble de formulaires gérés ensemble.
#  Ici : un formulaire LignePresenceForm pour chaque élève.
#
#  Django génère automatiquement le HTML et gère la
#  validation de tous les formulaires d'un coup.
#
#  COMMENT ÇA MARCHE :
#  ────────────────────
#  modelformset_factory() crée une classe de formset liée
#  au modèle LignePresence.
#
#  Dans la vue :
#    formset = PointageFormSet(queryset=feuille.lignes.all())
#    → génère un form pour chaque ligne existante
#
#  Dans le template :
#    {{ formset.management_form }}  ← obligatoire !
#    {% for form in formset %}
#      {{ form.statut }} {{ form.observations }}
#    {% endfor %}
#
from django.forms import modelformset_factory

PointageFormSet = modelformset_factory(
    LignePresence,
    form=LignePresenceForm,
    extra=0,
    # ↑ extra=0 : pas de lignes vides supplémentaires
    #   On travaille uniquement sur les lignes existantes
    can_delete=False,
    # ↑ can_delete=False : on ne peut pas supprimer une ligne
    #   (on ne peut que changer le statut)
)


# ============================================================
#  FORMULAIRE DE JUSTIFICATION
# ============================================================
class JustificationForm(forms.ModelForm):
    """
    Formulaire pour soumettre une justification d'absence.
    Rempli par le parent ou le censeur.
    """

    class Meta:
        model  = Justification
        fields = ['type_justification', 'motif', 'document']
        widgets = {
            'type_justification': forms.Select(attrs={
                'class': 'form-select'
            }),
            'motif': forms.Textarea(attrs={
                'class':       'form-control',
                'rows':        4,
                'placeholder': 'Décrivez le motif de l\'absence...',
            }),
            'document': forms.ClearableFileInput(attrs={
                'class':  'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png',
            }),
        }
        labels = {
            'type_justification': 'Type de justification',
            'motif':              'Motif détaillé *',
            'document':           'Document justificatif (optionnel)',
        }


# ============================================================
#  FORMULAIRE DE TRAITEMENT DE JUSTIFICATION (admin/censeur)
# ============================================================
class TraitementJustificationForm(forms.ModelForm):
    """
    Formulaire pour accepter ou refuser une justification.
    Utilisé par le censeur ou l'administrateur.
    """

    class Meta:
        model  = Justification
        fields = ['statut', 'commentaire_admin']
        widgets = {
            'statut': forms.Select(
                choices=[
                    ('acceptee', 'Accepter la justification'),
                    ('refusee',  'Refuser la justification'),
                ],
                attrs={'class': 'form-select'}
            ),
            'commentaire_admin': forms.Textarea(attrs={
                'class':       'form-control',
                'rows':        3,
                'placeholder': 'Commentaire (obligatoire si refus)...',
            }),
        }


# ============================================================
#  FORMULAIRE DE FILTRES (rapport d'absentéisme)
# ============================================================
class FiltreAbsenceForm(forms.Form):
    """
    Filtres pour le rapport d'absentéisme.
    Permet de filtrer par classe, élève, période...
    """

    classe = forms.ModelChoiceField(
        queryset=Classe.objects.none(),
        required=False,
        empty_label='— Toutes les classes —',
        label='Classe',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    date_debut = forms.DateField(
        required=False,
        label='Du',
        widget=forms.DateInput(attrs={
            'class': 'form-control form-control-sm',
            'type':  'date',
        })
    )

    date_fin = forms.DateField(
        required=False,
        label='Au',
        widget=forms.DateInput(attrs={
            'class': 'form-control form-control-sm',
            'type':  'date',
        })
    )

    statut = forms.ChoiceField(
        choices=[
            ('', '— Tous —'),
            ('absent',          'Absences non justifiées'),
            ('absent_justifie', 'Absences justifiées'),
            ('retard',          'Retards'),
        ],
        required=False,
        label='Type',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')
