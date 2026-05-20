# ============================================================
#  apps/emploi_du_temps/forms.py
# ============================================================

from django import forms
from django.core.exceptions import ValidationError
from .models import Creneau, Matiere, Salle, CreneauHoraire
from apps.eleves.models import Classe
from apps.core.models import AnneeScolaire


class CreneauForm(forms.ModelForm):
    """
    Formulaire de création / modification d'un créneau.
    Valide les conflits AVANT d'enregistrer en base.
    """

    class Meta:
        model  = Creneau
        fields = [
            'annee_scolaire', 'classe', 'matiere',
            'enseignant', 'salle', 'creneau_horaire', 'jour',
            'est_actif', 'observations',
        ]
        widgets = {
            'annee_scolaire':  forms.Select(attrs={'class': 'form-select'}),
            'classe':          forms.Select(attrs={'class': 'form-select'}),
            'matiere':         forms.Select(attrs={'class': 'form-select'}),
            'enseignant':      forms.Select(attrs={'class': 'form-select'}),
            'salle':           forms.Select(attrs={'class': 'form-select'}),
            'creneau_horaire': forms.Select(attrs={'class': 'form-select'}),
            'jour':            forms.Select(attrs={'class': 'form-select'}),
            'est_actif':       forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'observations':    forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Observations éventuelles...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pré-sélectionne l'année active
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['annee_scolaire'].initial = annee
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')

    def clean(self):
        """
        Appelle detecter_conflits() sur l'instance non encore sauvegardée.
        Si des conflits existent → erreur de formulaire avec message clair.
        """
        cleaned_data = super().clean()

        # On crée une instance temporaire pour tester les conflits
        # sans sauvegarder en BDD
        instance = Creneau(**{
            k: v for k, v in cleaned_data.items()
            if k in [f.name for f in Creneau._meta.fields]
        })
        if self.instance.pk:
            instance.pk = self.instance.pk

        conflits = instance.detecter_conflits()
        if conflits:
            for c in conflits:
                self.add_error(None, c['message'])
                # ↑ add_error(None, ...) = erreur globale (pas liée à un champ)

        return cleaned_data


class MatiereForm(forms.ModelForm):
    class Meta:
        model  = Matiere
        fields = ['nom', 'code', 'couleur', 'coefficient', 'est_principale']
        widgets = {
            'nom':           forms.TextInput(attrs={'class': 'form-control'}),
            'code':          forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: MATH'}),
            'couleur':       forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
            # ↑ type="color" = sélecteur de couleur natif du navigateur !
            'coefficient':   forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '10'}),
            'est_principale': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SalleForm(forms.ModelForm):
    class Meta:
        model  = Salle
        fields = ['nom', 'type_salle', 'capacite', 'est_disponible', 'description']
        widgets = {
            'nom':            forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Salle A1'}),
            'type_salle':     forms.Select(attrs={'class': 'form-select'}),
            'capacite':       forms.NumberInput(attrs={'class': 'form-control'}),
            'est_disponible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description':    forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class CreneauHoraireForm(forms.ModelForm):
    class Meta:
        model  = CreneauHoraire
        fields = ['nom', 'heure_debut', 'heure_fin', 'ordre']
        widgets = {
            'nom':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Créneau 1'}),
            'heure_debut': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'heure_fin':   forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'ordre':       forms.NumberInput(attrs={'class': 'form-control'}),
        }


class FiltreEmploiDuTempsForm(forms.Form):
    """
    Formulaire de filtre pour afficher l'emploi du temps
    d'une classe ou d'un enseignant.
    """
    classe = forms.ModelChoiceField(
        queryset=Classe.objects.none(),
        required=False,
        empty_label='— Choisir une classe —',
        label='Classe',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')
