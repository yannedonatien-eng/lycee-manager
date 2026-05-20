# ============================================================
#  apps/paie/forms.py
# ============================================================

from django import forms
from django.utils import timezone
from .models import RubriquePaie, BulletinSalaire, VirementSalaire
from apps.core.models import AnneeScolaire


class GenerationBulletinsForm(forms.Form):
    """
    Formulaire pour lancer la génération des bulletins en masse.
    L'admin choisit le mois et l'année.
    """

    MOIS_CHOIX = BulletinSalaire.MOIS_CHOIX

    mois = forms.ChoiceField(
        choices=MOIS_CHOIX,
        label='Mois',
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial=timezone.now().month,
    )

    annee = forms.IntegerField(
        label='Année',
        initial=timezone.now().year,
        min_value=2020,
        max_value=2035,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'style': 'width:100px',
        })
    )

    annee_scolaire = forms.ModelChoiceField(
        queryset=AnneeScolaire.objects.all(),
        label='Année scolaire',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pré-sélectionne l'année scolaire active
        annee_active = AnneeScolaire.get_active()
        if annee_active:
            self.fields['annee_scolaire'].initial = annee_active


class RubriquePaieForm(forms.ModelForm):
    """Formulaire pour créer/modifier une rubrique de paie"""

    class Meta:
        model  = RubriquePaie
        fields = [
            'code', 'nom', 'type_rubrique', 'mode_calcul',
            'montant_fixe', 'taux_pourcentage',
            'est_imposable', 'est_soumis_cnss',
            'ordre_affichage', 'est_active',
        ]
        widgets = {
            'code':             forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: PRIME_TRANSPORT',
                'style': 'text-transform:uppercase',
            }),
            'nom':              forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Indemnité de transport',
            }),
            'type_rubrique':    forms.Select(attrs={'class': 'form-select'}),
            'mode_calcul':      forms.Select(attrs={'class': 'form-select'}),
            'montant_fixe':     forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
            }),
            'taux_pourcentage': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0', 'max': '100', 'step': '0.01',
            }),
            'est_imposable':    forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'est_soumis_cnss':  forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'ordre_affichage':  forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'est_active':       forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'montant_fixe':     'Montant fixe (FCFA)',
            'taux_pourcentage': 'Taux (%)',
        }


class VirementForm(forms.ModelForm):
    """Formulaire pour enregistrer un virement de salaire"""

    class Meta:
        model  = VirementSalaire
        fields = [
            'date_virement', 'mode_paiement',
            'reference', 'observations'
        ]
        widgets = {
            'date_virement':  forms.DateInput(attrs={
                'class': 'form-control',
                'type':  'date',
            }),
            'mode_paiement':  forms.Select(attrs={'class': 'form-select'}),
            'reference':      forms.TextInput(attrs={
                'class':       'form-control',
                'placeholder': 'Numéro de référence...',
            }),
            'observations':   forms.Textarea(attrs={
                'class': 'form-control',
                'rows':  2,
            }),
        }


class FiltreBulletinForm(forms.Form):
    """Filtres pour la liste des bulletins"""

    mois = forms.ChoiceField(
        choices=[('', '— Tous les mois —')] + list(BulletinSalaire.MOIS_CHOIX),
        required=False,
        label='Mois',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    annee = forms.IntegerField(
        required=False,
        initial=timezone.now().year,
        label='Année',
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-sm',
            'style': 'width:90px',
        })
    )

    statut = forms.ChoiceField(
        choices=[('', '— Tous —')] + list(BulletinSalaire.STATUT_CHOIX),
        required=False,
        label='Statut',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )
