# ============================================================
#  apps/bibliotheque/forms.py
# ============================================================

from django import forms
from django.utils import timezone
from datetime import timedelta
from .models import Ouvrage, Pret, Document, CategorieOuvrage


class OuvrageForm(forms.ModelForm):
    class Meta:
        model  = Ouvrage
        fields = ['titre', 'auteur', 'editeur', 'isbn', 'annee_edition',
                  'type_ouvrage', 'categorie', 'description',
                  'couverture', 'nb_exemplaires']
        widgets = {
            'titre':        forms.TextInput(attrs={'class': 'form-control'}),
            'auteur':       forms.TextInput(attrs={'class': 'form-control'}),
            'editeur':      forms.TextInput(attrs={'class': 'form-control'}),
            'isbn':         forms.TextInput(attrs={'class': 'form-control'}),
            'annee_edition':forms.NumberInput(attrs={'class': 'form-control', 'min': '1900', 'max': '2030'}),
            'type_ouvrage': forms.Select(attrs={'class': 'form-select'}),
            'categorie':    forms.Select(attrs={'class': 'form-select'}),
            'description':  forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'couverture':   forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'nb_exemplaires':forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
        }


class PretForm(forms.ModelForm):
    class Meta:
        model  = Pret
        fields = ['ouvrage', 'eleve', 'enseignant', 'date_pret', 'date_retour_prevue', 'observations']
        widgets = {
            'ouvrage':            forms.Select(attrs={'class': 'form-select'}),
            'eleve':              forms.Select(attrs={'class': 'form-select'}),
            'enseignant':         forms.Select(attrs={'class': 'form-select'}),
            'date_pret':          forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_retour_prevue': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'observations':       forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Date de retour par défaut = 14 jours
        self.fields['date_retour_prevue'].initial = (
            timezone.now().date() + timedelta(days=14)
        )
        # Seuls les ouvrages disponibles
        from .models import Ouvrage
        self.fields['ouvrage'].queryset = Ouvrage.objects.filter(
            nb_exemplaires__gt=0
        ).order_by('titre')

    def clean(self):
        cleaned_data = super().clean()
        eleve      = cleaned_data.get('eleve')
        enseignant = cleaned_data.get('enseignant')
        ouvrage    = cleaned_data.get('ouvrage')

        if not eleve and not enseignant:
            raise forms.ValidationError("Sélectionnez un élève ou un enseignant.")
        if eleve and enseignant:
            raise forms.ValidationError("Choisissez soit un élève, soit un enseignant (pas les deux).")
        if ouvrage and not ouvrage.est_disponible:
            raise forms.ValidationError(f"L'ouvrage « {ouvrage.titre} » n'est plus disponible.")
        return cleaned_data


class DocumentForm(forms.ModelForm):
    class Meta:
        model  = Document
        fields = ['titre', 'description', 'type_doc', 'matiere', 'niveau', 'fichier']
        widgets = {
            'titre':       forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'type_doc':    forms.Select(attrs={'class': 'form-select'}),
            'matiere':     forms.Select(attrs={'class': 'form-select'}),
            'niveau':      forms.Select(attrs={'class': 'form-select'}),
            'fichier':     forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }
