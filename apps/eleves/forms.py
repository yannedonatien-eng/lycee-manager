# ============================================================
#  apps/eleves/forms.py
#  Les formulaires de l'app élèves
#
#  QU'EST-CE QU'UN FORMULAIRE DJANGO ?
#  ─────────────────────────────────────
#  Un formulaire Django, c'est une classe Python qui :
#  1. Génère les champs HTML (<input>, <select>, etc.)
#  2. Valide les données envoyées par l'utilisateur
#  3. Affiche les erreurs si les données sont invalides
#  4. Renvoie les données nettoyées (clean) si tout est bon
#
#  Il existe deux types de formulaires :
#  • forms.Form      → formulaire manuel, champs définis à la main
#  • forms.ModelForm → formulaire lié à un modèle (génère les champs
#                      automatiquement depuis les champs du modèle)
#
#  On utilise surtout ModelForm : c'est plus rapide et plus cohérent.
# ============================================================

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Eleve, Tuteur, Inscription, Classe, LienFamilial
from apps.core.models import AnneeScolaire


# ============================================================
#  FORMULAIRE ÉLÈVE
# ============================================================
class EleveForm(forms.ModelForm):
    """
    Formulaire pour créer ou modifier un élève.

    ModelForm lit le modèle Eleve et génère automatiquement
    les champs correspondants. On personnalise ce qu'on veut.
    """

    class Meta:
        # ──────────────────────────────────────────────────────
        # model : le modèle sur lequel ce formulaire est basé
        # ──────────────────────────────────────────────────────
        model = Eleve

        # ──────────────────────────────────────────────────────
        # fields : les champs à inclure dans le formulaire
        # On exclut : matricule (généré auto), user (assigné plus tard),
        #             tuteurs (géré séparément), created_at, updated_at
        # ──────────────────────────────────────────────────────
        fields = [
            'nom', 'prenom', 'sexe', 'date_naissance',
            'lieu_naissance', 'nationalite', 'photo',
            'statut', 'est_redoublant',
            'groupe_sanguin', 'allergies',
        ]

        # ──────────────────────────────────────────────────────
        # widgets : personnalise le rendu HTML de chaque champ
        # Un widget = l'élément HTML généré pour un champ
        # ──────────────────────────────────────────────────────
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                # ↑ class Bootstrap pour le style
                'placeholder': 'Ex: KABORÉ',
                'style': 'text-transform: uppercase;',
                # ↑ Force la saisie en majuscules côté CSS
            }),
            'prenom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Ablassé',
            }),
            'sexe': forms.Select(attrs={
                'class': 'form-select',
                # ↑ form-select = classe Bootstrap pour les <select>
            }),
            'date_naissance': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                # ↑ type="date" = calendrier natif du navigateur
            }),
            'lieu_naissance': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Ouagadougou',
            }),
            'nationalite': forms.TextInput(attrs={
                'class': 'form-control',
            }),
            'photo': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                # ↑ N'accepte que les images
            }),
            'statut': forms.Select(attrs={
                'class': 'form-select',
            }),
            'est_redoublant': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                # ↑ Classe Bootstrap pour les cases à cocher
            }),
            'groupe_sanguin': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: A+',
            }),
            'allergies': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                # ↑ rows = hauteur du textarea en lignes
                'placeholder': 'Décrivez les allergies ou problèmes de santé connus...',
            }),
        }

        # ──────────────────────────────────────────────────────
        # labels : surcharge les noms des champs affichés
        # ──────────────────────────────────────────────────────
        labels = {
            'nom':            'Nom de famille *',
            'prenom':         'Prénom(s) *',
            'sexe':           'Sexe *',
            'date_naissance': 'Date de naissance *',
            'lieu_naissance': 'Lieu de naissance *',
            'est_redoublant': 'Élève redoublant',
        }

    # ──────────────────────────────────────────────────────────
    # MÉTHODES DE VALIDATION PERSONNALISÉES
    # ──────────────────────────────────────────────────────────
    # Django appelle automatiquement clean_<nom_du_champ>()
    # quand le formulaire est soumis. C'est là qu'on met
    # nos règles de validation métier.

    def clean_nom(self):
        """
        Validation du champ 'nom'.
        clean_nom() est appelé automatiquement par Django.
        """
        nom = self.cleaned_data.get('nom', '')
        # cleaned_data contient les données validées et nettoyées
        # (types Python corrects, strip des espaces, etc.)

        if nom:
            # Force le nom en majuscules
            nom = nom.strip().upper()

        return nom  # IMPORTANT : toujours retourner la valeur

    def clean_prenom(self):
        """Met la première lettre de chaque prénom en majuscule"""
        prenom = self.cleaned_data.get('prenom', '')
        if prenom:
            # title() met en majuscule la 1ère lettre de chaque mot
            prenom = prenom.strip().title()
        return prenom

    def clean_date_naissance(self):
        """
        Vérifie que la date de naissance est cohérente :
        - L'élève ne peut pas être né dans le futur
        - L'élève doit avoir entre 8 et 30 ans
        """
        date = self.cleaned_data.get('date_naissance')
        if date:
            today = timezone.now().date()
            age = today.year - date.year - (
                (today.month, today.day) < (date.month, date.day)
            )

            if date > today:
                raise ValidationError(
                    "La date de naissance ne peut pas être dans le futur."
                )
                # ↑ ValidationError affiche un message d'erreur
                #   sous le champ dans le formulaire

            if age < 8:
                raise ValidationError(
                    f"L'élève ne peut pas avoir moins de 8 ans ({age} ans calculés)."
                )

            if age > 30:
                raise ValidationError(
                    f"L'âge calculé ({age} ans) semble incorrect. "
                    "Vérifiez la date de naissance."
                )

        return date

    def clean(self):
        """
        Validation globale (plusieurs champs en même temps).
        clean() est appelé après tous les clean_<champ>().
        """
        cleaned_data = super().clean()
        # super().clean() appelle la validation de ModelForm en premier

        # Exemple : vérification cohérence nom + prénom
        nom = cleaned_data.get('nom', '')
        prenom = cleaned_data.get('prenom', '')

        if nom and prenom and nom.strip() == prenom.strip().upper():
            raise ValidationError(
                "Le nom et le prénom ne peuvent pas être identiques."
            )

        return cleaned_data


# ============================================================
#  FORMULAIRE TUTEUR
# ============================================================
class TuteurForm(forms.ModelForm):
    """Formulaire pour créer ou modifier un tuteur"""

    class Meta:
        model = Tuteur
        fields = [
            'nom', 'prenom', 'lien_parente',
            'telephone', 'telephone2',
            'email', 'adresse', 'profession',
        ]
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de famille',
                'style': 'text-transform: uppercase;',
            }),
            'prenom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Prénom(s)',
            }),
            'lien_parente': forms.Select(attrs={
                'class': 'form-select',
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 70 12 34 56',
                'type': 'tel',
                # ↑ type="tel" = clavier téléphone sur mobile
            }),
            'telephone2': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Optionnel',
                'type': 'tel',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'exemple@email.com',
            }),
            'adresse': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Secteur, quartier, ville...',
            }),
            'profession': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Commerçant(e)',
            }),
        }

    def clean_nom(self):
        nom = self.cleaned_data.get('nom', '')
        return nom.strip().upper() if nom else nom

    def clean_prenom(self):
        prenom = self.cleaned_data.get('prenom', '')
        return prenom.strip().title() if prenom else prenom


# ============================================================
#  FORMULAIRE LIEN FAMILIAL
# ============================================================
class LienFamilialForm(forms.ModelForm):
    """
    Formulaire pour définir le lien entre un élève et un tuteur.
    Utilisé comme formulaire inline (associé au formulaire Tuteur).
    """

    class Meta:
        model = LienFamilial
        fields = ['est_principal', 'peut_recuperer']
        widgets = {
            'est_principal': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
            'peut_recuperer': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        labels = {
            'est_principal':  'Contact principal (prioritaire)',
            'peut_recuperer': 'Autorisé à récupérer l\'enfant',
        }


# ============================================================
#  FORMULAIRE D'INSCRIPTION
# ============================================================
class InscriptionForm(forms.ModelForm):
    """
    Formulaire pour inscrire un élève dans une classe
    pour une année scolaire donnée.
    """

    class Meta:
        model = Inscription
        fields = [
            'classe', 'annee_scolaire',
            'date_inscription', 'numero_place', 'observations',
        ]
        widgets = {
            'classe': forms.Select(attrs={
                'class': 'form-select',
            }),
            'annee_scolaire': forms.Select(attrs={
                'class': 'form-select',
            }),
            'date_inscription': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
            'numero_place': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '100',
            }),
            'observations': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observations particulières...',
            }),
        }

    def __init__(self, *args, **kwargs):
        """
        __init__ est appelé quand on crée une instance du formulaire.
        On l'utilise ici pour pré-sélectionner l'année scolaire active.

        Utilisation dans la vue :
            form = InscriptionForm()         → création vide
            form = InscriptionForm(request.POST)  → avec données soumises
        """
        super().__init__(*args, **kwargs)

        # Pré-sélectionne l'année scolaire active dans la liste déroulante
        annee_active = AnneeScolaire.get_active()
        if annee_active:
            self.fields['annee_scolaire'].initial = annee_active

        # Ne montre que les classes de l'année active
        if annee_active:
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee_active
            ).select_related('niveau')
            # ↑ select_related('niveau') : charge les données du niveau
            #   en une seule requête SQL (optimisation)

    def clean(self):
        """Vérifie qu'il reste de la place dans la classe"""
        cleaned_data = super().clean()
        classe = cleaned_data.get('classe')

        if classe and classe.places_restantes <= 0:
            raise ValidationError(
                f"La classe {classe} est complète "
                f"(effectif maximum : {classe.effectif_max} élèves)."
            )

        return cleaned_data


# ============================================================
#  FORMULAIRE DE RECHERCHE D'ÉLÈVES
# ============================================================
class RechercheEleveForm(forms.Form):
    """
    Formulaire de recherche/filtrage dans la liste des élèves.

    Remarque : c'est un forms.Form (pas ModelForm) car il ne
    correspond à aucun modèle — c'est juste un filtre.
    """

    # Champ texte libre pour chercher par nom, prénom, matricule
    q = forms.CharField(
        required=False,
        # ↑ required=False : le champ peut être vide
        label='',
        widget=forms.TextInput(attrs={
            'class':       'form-control',
            'placeholder': 'Rechercher par nom, prénom, matricule...',
            'autocomplete': 'off',
        })
    )

    # Filtre par classe
    classe = forms.ModelChoiceField(
        # ↑ ModelChoiceField : liste déroulante peuplée depuis la BDD
        queryset=Classe.objects.none(),
        # ↑ On commence avec un queryset vide,
        #   on le remplit dans __init__
        required=False,
        empty_label='— Toutes les classes —',
        label='Classe',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    # Filtre par statut
    statut = forms.ChoiceField(
        choices=[('', '— Tous les statuts —')] + Eleve.STATUT_CHOIX,
        required=False,
        label='Statut',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    # Filtre par sexe
    sexe = forms.ChoiceField(
        choices=[('', '— Tous —'), ('M', 'Masculin'), ('F', 'Féminin')],
        required=False,
        label='Sexe',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Peuple la liste des classes avec les classes de l'année active
        annee_active = AnneeScolaire.get_active()
        if annee_active:
            self.fields['classe'].queryset = Classe.objects.filter(
                annee_scolaire=annee_active
            ).select_related('niveau').order_by('niveau__ordre', 'lettre')
