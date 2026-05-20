# ============================================================
#  apps/notes/forms.py
# ============================================================

from django import forms
from django.forms import modelformset_factory
from .models import Note, Bulletin, LigneBulletin, Periode
from apps.eleves.models import Classe, Eleve
from apps.emploi_du_temps.models import Matiere
from apps.core.models import AnneeScolaire


class NoteForm(forms.ModelForm):
    """Formulaire pour saisir UNE note"""

    class Meta:
        model  = Note
        fields = [
            'valeur', 'note_sur', 'coefficient',
            'type_evaluation', 'date_evaluation', 'observations'
        ]
        widgets = {
            'valeur': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm',
                'min': '0', 'max': '20', 'step': '0.25',
                'style': 'width:90px',
            }),
            'note_sur': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm',
                'style': 'width:70px',
            }),
            'coefficient': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm',
                'min': '1', 'max': '5',
                'style': 'width:70px',
            }),
            'type_evaluation': forms.Select(attrs={
                'class': 'form-select form-select-sm',
            }),
            'date_evaluation': forms.DateInput(attrs={
                'class': 'form-control form-control-sm',
                'type':  'date',
            }),
            'observations': forms.TextInput(attrs={
                'class': 'form-control form-control-sm',
                'placeholder': 'Observation...',
            }),
        }


# Formset pour saisir les notes de plusieurs élèves en même temps
SaisieNotesFormSet = modelformset_factory(
    Note,
    form=NoteForm,
    extra=0,
    can_delete=True,
    # ↑ can_delete=True : on peut supprimer une note
)


class SaisieNotesFiltreForm(forms.Form):
    """
    Formulaire de sélection avant la saisie des notes.
    L'enseignant choisit : classe + matière + période
    avant de voir la liste des élèves.
    """

    classe = forms.ModelChoiceField(
        queryset=Classe.objects.none(),
        label='Classe',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    matiere = forms.ModelChoiceField(
        queryset=Matiere.objects.filter(est_principale=True),
        label='Matière',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    periode = forms.ModelChoiceField(
        queryset=Periode.objects.none(),
        label='Période',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    type_evaluation = forms.ChoiceField(
        choices=Note.TYPE_EVAL_CHOIX,
        label='Type d\'évaluation',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    date_evaluation = forms.DateField(
        label='Date de l\'évaluation',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type':  'date',
        })
    )

    note_sur = forms.IntegerField(
        initial=20,
        label='Notée sur',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'style': 'width:80px',
        })
    )

    coefficient = forms.IntegerField(
        initial=1,
        min_value=1,
        max_value=5,
        label='Coefficient de l\'évaluation',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'style': 'width:80px',
        })
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['periode'].queryset = Periode.objects.filter(
                annee_scolaire=annee
            )
            # Pré-sélectionne la période active
            periode_active = Periode.get_active()
            if periode_active:
                self.fields['periode'].initial = periode_active

            # Filtre les classes selon le rôle
            if self.user and hasattr(self.user, 'enseignant_profil'):
                enseignant   = self.user.enseignant_profil
                classes_ids  = enseignant.creneaux.filter(
                    annee_scolaire=annee
                ).values_list('classe_id', flat=True).distinct()
                self.fields['classe'].queryset = Classe.objects.filter(
                    id__in=classes_ids
                ).select_related('niveau')
            else:
                self.fields['classe'].queryset = Classe.objects.filter(
                    annee_scolaire=annee
                ).select_related('niveau').order_by('niveau__ordre', 'lettre')


class AppreciationForm(forms.ModelForm):
    """Formulaire pour saisir l'appréciation d'une ligne de bulletin"""

    class Meta:
        model  = LigneBulletin
        fields = ['appreciation']
        widgets = {
            'appreciation': forms.TextInput(attrs={
                'class':       'form-control form-control-sm',
                'placeholder': 'Appréciation...',
                'maxlength':   '200',
            })
        }


AppreciationFormSet = modelformset_factory(
    LigneBulletin,
    form=AppreciationForm,
    extra=0,
    can_delete=False,
)


class BulletinAppreciationForm(forms.ModelForm):
    """
    Formulaire pour l'appréciation globale du conseil de classe.
    """
    class Meta:
        model  = Bulletin
        fields = ['appreciation_conseil', 'decision']
        widgets = {
            'appreciation_conseil': forms.Textarea(attrs={
                'class': 'form-control',
                'rows':  3,
                'placeholder': 'Appréciation du conseil de classe...',
            }),
            'decision': forms.Select(attrs={
                'class': 'form-select',
            }),
        }


class PeriodeForm(forms.ModelForm):
    """Formulaire pour créer/modifier une période"""
    class Meta:
        model  = Periode
        fields = ['annee_scolaire', 'type_periode', 'numero', 'date_debut', 'date_fin', 'est_active']
        widgets = {
            'annee_scolaire': forms.Select(attrs={'class': 'form-select'}),
            'type_periode':   forms.Select(attrs={'class': 'form-select'}),
            'numero':         forms.Select(attrs={'class': 'form-select'}),
            'date_debut':     forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin':       forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'est_active':     forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
