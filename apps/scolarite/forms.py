# ============================================================
#  apps/scolarite/forms.py
# ============================================================

from django import forms
from django.utils import timezone
from .models import TarifScolarite, FraisScolarite, Paiement
from apps.eleves.models import Eleve, Classe
from apps.core.models import AnneeScolaire


class TarifScolariteForm(forms.ModelForm):
    """Formulaire pour définir les tarifs par niveau"""

    class Meta:
        model  = TarifScolarite
        fields = [
            'annee_scolaire', 'niveau',
            'montant_total', 'frais_inscription',
            'nb_tranches', 'description'
        ]
        widgets = {
            'annee_scolaire':   forms.Select(attrs={'class': 'form-select'}),
            'niveau':           forms.Select(attrs={'class': 'form-select'}),
            'montant_total':    forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0',
                'placeholder': 'Ex: 85000'
            }),
            'frais_inscription': forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0'
            }),
            'nb_tranches':      forms.NumberInput(attrs={
                'class': 'form-control', 'min': '1', 'max': '12'
            }),
            'description':      forms.Textarea(attrs={
                'class': 'form-control', 'rows': 2,
                'placeholder': 'Ce qui est inclus...'
            }),
        }
        labels = {
            'montant_total':    'Montant total des frais (FCFA)',
            'frais_inscription': 'Frais d\'inscription (FCFA)',
            'nb_tranches':      'Nombre de tranches autorisées',
        }


class FraisScolariteForm(forms.ModelForm):
    """
    Formulaire pour créer/modifier le compte de scolarité d'un élève.
    Permet d'appliquer des remises ou exonérations.
    """

    class Meta:
        model  = FraisScolarite
        fields = [
            'tarif', 'montant_du', 'remise',
            'motif_exoneration', 'date_limite', 'observations'
        ]
        widgets = {
            'tarif':             forms.Select(attrs={'class': 'form-select'}),
            'montant_du':        forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0'
            }),
            'remise':            forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0'
            }),
            'motif_exoneration': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Boursier, Indigent, Orphelin...'
            }),
            'date_limite':       forms.DateInput(attrs={
                'class': 'form-control', 'type': 'date'
            }),
            'observations':      forms.Textarea(attrs={
                'class': 'form-control', 'rows': 2
            }),
        }
        labels = {
            'montant_du': 'Montant à payer (FCFA)',
            'remise':     'Remise accordée (FCFA)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['tarif'].queryset = TarifScolarite.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau')

    def clean(self):
        cleaned_data = super().clean()
        montant_du   = cleaned_data.get('montant_du', 0)
        remise       = cleaned_data.get('remise', 0)

        if remise and montant_du and remise > montant_du:
            raise forms.ValidationError(
                "La remise ne peut pas dépasser le montant dû."
            )
        return cleaned_data


class PaiementForm(forms.ModelForm):
    """
    Formulaire pour enregistrer un paiement.
    C'est le formulaire utilisé quotidiennement par le caissier.
    """

    class Meta:
        model  = Paiement
        fields = [
            'montant', 'mode_paiement',
            'date_paiement', 'reference', 'observations'
        ]
        widgets = {
            'montant':       forms.NumberInput(attrs={
                'class': 'form-control',
                'min':   '1000',
                'step':  '1000',
                'placeholder': 'Montant en FCFA (multiple de 1 000)',
            }),
            'mode_paiement': forms.Select(attrs={'class': 'form-select'}),
            'date_paiement': forms.DateInput(attrs={
                'class': 'form-control',
                'type':  'date',
                'value': timezone.now().date().isoformat(),
            }),
            'reference':     forms.TextInput(attrs={
                'class':       'form-control',
                'placeholder': 'Référence Mobile Money, N° chèque...',
            }),
            'observations':  forms.TextInput(attrs={
                'class':       'form-control',
                'placeholder': 'Observation...',
            }),
        }

    def __init__(self, frais=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.frais = frais
        if frais:
            self.fields['montant'].initial = frais.solde_restant
            self.fields['montant'].widget.attrs['max'] = float(frais.solde_restant)

    def clean_montant(self):
        montant = self.cleaned_data.get('montant')

        # Vérifie que le montant est un multiple de 1000
        if montant and montant % 1000 != 0:
            raise forms.ValidationError(
                f"Le montant doit être un multiple de 1 000 FCFA. "
                f"Valeur saisie : {int(montant):,} FCFA. "
                f"Exemple valide : {int(montant // 1000 * 1000):,} FCFA.".replace(',', ' ')
            )

        # Vérifie que le montant ne dépasse pas le solde restant
        if self.frais and montant and montant > self.frais.solde_restant:
            raise forms.ValidationError(
                f"Le montant ({int(montant):,} FCFA) dépasse le solde restant "
                f"({int(self.frais.solde_restant):,} FCFA).".replace(',', ' ')
            )

        return montant


class RechercheScolariteForm(forms.Form):
    """Formulaire de recherche dans la liste des frais de scolarité"""

    q = forms.CharField(
        required=False,
        label='',
        widget=forms.TextInput(attrs={
            'class':       'form-control',
            'placeholder': 'Rechercher par nom, matricule...',
        })
    )

    classe = forms.ModelChoiceField(
        queryset=Classe.objects.none(),
        required=False,
        empty_label='— Toutes les classes —',
        label='Classe',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    statut = forms.ChoiceField(
        choices=[('', '— Tous les statuts —')] + FraisScolarite.STATUT_CHOIX,
        required=False,
        label='Statut',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        annee = AnneeScolaire.get_active()
        if annee:
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')
