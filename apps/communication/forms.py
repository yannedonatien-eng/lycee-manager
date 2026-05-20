# ============================================================
#  apps/communication/forms.py
# ============================================================

from django import forms
from .models import Annonce, Message
from apps.core.models import User


class AnnonceForm(forms.ModelForm):
    class Meta:
        model  = Annonce
        fields = [
            'titre', 'contenu', 'categorie', 'destinataires',
            'date_expiration', 'est_epinglee', 'piece_jointe'
        ]
        widgets = {
            'titre':           forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Titre de l\'annonce...'
            }),
            'contenu':         forms.Textarea(attrs={
                'class': 'form-control', 'rows': 6,
                'placeholder': 'Contenu de l\'annonce...'
            }),
            'categorie':       forms.Select(attrs={'class': 'form-select'}),
            'destinataires':   forms.Select(attrs={'class': 'form-select'}),
            'date_expiration': forms.DateInput(attrs={
                'class': 'form-control', 'type': 'date'
            }),
            'est_epinglee':    forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'piece_jointe':    forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model  = Message
        fields = ['destinataire', 'sujet', 'contenu']
        widgets = {
            'destinataire': forms.Select(attrs={'class': 'form-select'}),
            'sujet':        forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Sujet du message...'
            }),
            'contenu':      forms.Textarea(attrs={
                'class': 'form-control', 'rows': 8,
                'placeholder': 'Votre message...'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.expediteur = kwargs.pop('expediteur', None)
        super().__init__(*args, **kwargs)
        # On ne peut pas s'envoyer un message à soi-même
        if self.expediteur:
            self.fields['destinataire'].queryset = User.objects.exclude(
                pk=self.expediteur.pk
            ).filter(is_active=True).order_by('last_name', 'first_name')
