# ============================================================
#  apps/personnel/forms.py
# ============================================================

from django import forms
from django.utils import timezone
from .models import Enseignant, PersonnelAdmin, Contrat, CongeAbsence, Categorie
from apps.core.models import User


class EnseignantForm(forms.ModelForm):
    """
    Formulaire de création / modification d'un enseignant.
    On crée d'abord le compte User, puis le profil Enseignant.
    """

    # Champs du compte User intégrés dans ce formulaire
    # ↑ On déclare ces champs manuellement car ils viennent
    #   du modèle User, pas de Enseignant
    first_name = forms.CharField(
        label='Prénom(s)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Prénom(s)'})
    )
    last_name = forms.CharField(
        label='Nom de famille',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'NOM',
            'style': 'text-transform:uppercase'
        })
    )
    email = forms.EmailField(
        required=False,
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    telephone = forms.CharField(
        required=False,
        label='Téléphone',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: 70 12 34 56'})
    )

    class Meta:
        model  = Enseignant
        fields = [
            'categorie', 'specialite', 'diplome',
            'date_prise_service', 'date_naissance',
            'heures_semaine', 'banque', 'numero_compte',
            'photo', 'observations',
        ]
        widgets = {
            'categorie':          forms.Select(attrs={'class': 'form-select'}),
            'specialite':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Mathématiques'}),
            'diplome':            forms.Select(attrs={'class': 'form-select'}),
            'date_prise_service': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_naissance':     forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'heures_semaine':     forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '40'}),
            'banque':             forms.TextInput(attrs={'class': 'form-control'}),
            'numero_compte':      forms.TextInput(attrs={'class': 'form-control'}),
            'photo':              forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'observations':       forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_last_name(self):
        return self.cleaned_data.get('last_name', '').strip().upper()

    def clean_first_name(self):
        return self.cleaned_data.get('first_name', '').strip().title()


class PersonnelAdminForm(forms.ModelForm):
    """Formulaire pour le personnel administratif"""

    first_name = forms.CharField(
        label='Prénom(s)',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        label='Nom de famille',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'style': 'text-transform:uppercase'
        })
    )
    email = forms.EmailField(
        required=False,
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    telephone = forms.CharField(
        required=False,
        label='Téléphone',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model  = PersonnelAdmin
        fields = [
            'poste', 'categorie',
            'date_prise_service', 'date_naissance',
            'banque', 'numero_compte', 'observations',
        ]
        widgets = {
            'poste':              forms.Select(attrs={'class': 'form-select'}),
            'categorie':          forms.Select(attrs={'class': 'form-select'}),
            'date_prise_service': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_naissance':     forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'banque':             forms.TextInput(attrs={'class': 'form-control'}),
            'numero_compte':      forms.TextInput(attrs={'class': 'form-control'}),
            'observations':       forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_last_name(self):
        return self.cleaned_data.get('last_name', '').strip().upper()


class ContratForm(forms.ModelForm):
    """Formulaire pour créer un contrat"""

    class Meta:
        model  = Contrat
        fields = [
            'type_contrat', 'date_debut', 'date_fin',
            'salaire_contractuel', 'statut', 'document', 'observations'
        ]
        widgets = {
            'type_contrat':         forms.Select(attrs={'class': 'form-select'}),
            'date_debut':           forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin':             forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'salaire_contractuel':  forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'statut':               forms.Select(attrs={'class': 'form-select'}),
            'document':             forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'observations':         forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
        labels = {
            'salaire_contractuel': 'Salaire contractuel (FCFA)',
        }

    def clean(self):
        cleaned_data = super().clean()
        date_debut   = cleaned_data.get('date_debut')
        date_fin     = cleaned_data.get('date_fin')
        type_contrat = cleaned_data.get('type_contrat')

        if date_fin and date_debut and date_fin <= date_debut:
            raise forms.ValidationError(
                "La date de fin doit être après la date de début."
            )
        if type_contrat == 'cdd' and not date_fin:
            raise forms.ValidationError(
                "Un CDD doit obligatoirement avoir une date de fin."
            )
        return cleaned_data


class CongeAbsenceForm(forms.ModelForm):
    """Formulaire de demande de congé / déclaration d'absence"""

    class Meta:
        model  = CongeAbsence
        fields = [
            'type_conge', 'date_debut', 'date_fin',
            'motif', 'document_justificatif'
        ]
        widgets = {
            'type_conge':             forms.Select(attrs={'class': 'form-select'}),
            'date_debut':             forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin':               forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'motif':                  forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Motif détaillé...'}),
            'document_justificatif':  forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        date_debut   = cleaned_data.get('date_debut')
        date_fin     = cleaned_data.get('date_fin')

        if date_debut and date_fin:
            if date_fin < date_debut:
                raise forms.ValidationError(
                    "La date de fin ne peut pas être avant la date de début."
                )
            nb_jours = (date_fin - date_debut).days + 1
            if nb_jours > 90:
                raise forms.ValidationError(
                    f"La durée du congé ({nb_jours} jours) semble excessive. "
                    "Veuillez vérifier les dates."
                )
        return cleaned_data


class CategorieForm(forms.ModelForm):
    """Formulaire pour les catégories professionnelles"""

    class Meta:
        model  = Categorie
        fields = [
            'nom', 'type_personnel',
            'salaire_base', 'heures_reglementaires'
        ]
        widgets = {
            'nom':                   forms.TextInput(attrs={'class': 'form-control'}),
            'type_personnel':        forms.Select(attrs={'class': 'form-select'}),
            'salaire_base':          forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'heures_reglementaires': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '40'}),
        }
        labels = {
            'salaire_base':          'Salaire de base (FCFA)',
            'heures_reglementaires': 'Heures réglementaires / semaine',
        }
