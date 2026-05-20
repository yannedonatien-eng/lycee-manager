# ============================================================
#  apps/emploi_du_temps/models.py
#
#  Les modèles de l'emploi du temps :
#
#  Matiere ──────────────────────────────────┐
#  Salle ────────────────────────────────────┤
#  Enseignant (depuis personnel) ────────────┤→ Creneau
#  Classe (depuis eleves) ───────────────────┘
#
#  Un Creneau = "Le lundi de 8h à 10h, Mr Kaboré enseigne
#                les Maths à la Terminale D en Salle A1"
#
#  SCHÉMA MENTAL :
#  ───────────────
#  Semaine scolaire = grille de créneaux horaires.
#  Chaque case de la grille = un Creneau.
#  Chaque Creneau relie : Jour + Heure + Matiere + Enseignant
#                         + Classe + Salle + AnneeScolaire
# ============================================================

from django.db import models
from django.core.exceptions import ValidationError
from apps.core.models import AnneeScolaire


# ============================================================
#  MODÈLE MATIÈRE
# ============================================================
#
#  Représente une discipline enseignée : Maths, Français, SVT...
#  Table : emploi_du_temps_matiere
#
class Matiere(models.Model):

    # Couleur pour l'affichage dans le calendrier (ex: "#3498db")
    COULEURS_DEFAUT = [
        ('#3498db', 'Bleu'),
        ('#2ecc71', 'Vert'),
        ('#e74c3c', 'Rouge'),
        ('#f39c12', 'Orange'),
        ('#9b59b6', 'Violet'),
        ('#1abc9c', 'Turquoise'),
        ('#e67e22', 'Carotte'),
        ('#34495e', 'Gris foncé'),
    ]

    nom = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nom de la matière'
    )

    code = models.CharField(
        max_length=10,
        unique=True,
        verbose_name='Code',
        help_text='Ex: MATH, FR, SVT, PC, HG...'
    )

    couleur = models.CharField(
        max_length=7,
        default='#3498db',
        verbose_name='Couleur',
        help_text='Code couleur hexadécimal pour le calendrier (ex: #3498db)'
    )

    coefficient = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Coefficient',
        help_text='Coefficient utilisé pour le calcul de la moyenne générale'
    )

    est_principale = models.BooleanField(
        default=True,
        verbose_name='Matière principale',
        help_text='Décocher pour les matières optionnelles ou activités'
    )

    class Meta:
        verbose_name = 'Matière'
        verbose_name_plural = 'Matières'
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.code})"


# ============================================================
#  MODÈLE SALLE
# ============================================================
#
#  Représente une salle physique du lycée.
#  On doit savoir quelle salle est occupée à quel moment
#  pour détecter les conflits.
#  Table : emploi_du_temps_salle
#
class Salle(models.Model):

    TYPE_CHOIX = [
        ('classe',      'Salle de classe'),
        ('labo',        'Laboratoire'),
        ('info',        'Salle informatique'),
        ('sport',       'Terrain de sport'),
        ('biblio',      'Bibliothèque'),
        ('conference',  'Salle de conférence'),
        ('autre',       'Autre'),
    ]

    nom = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Nom / Numéro',
        help_text='Ex: Salle A1, Labo SVT, Terrain principal'
    )

    type_salle = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        default='classe',
        verbose_name='Type de salle'
    )

    capacite = models.PositiveSmallIntegerField(
        default=60,
        verbose_name='Capacité (nombre de places)'
    )

    est_disponible = models.BooleanField(
        default=True,
        verbose_name='Disponible',
        help_text='Décocher si la salle est fermée pour travaux'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Description / Équipements'
    )

    class Meta:
        verbose_name = 'Salle'
        verbose_name_plural = 'Salles'
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.get_type_salle_display()}, {self.capacite} places)"


# ============================================================
#  MODÈLE CRÉNEAU HORAIRE (TimeSlot)
# ============================================================
#
#  Définit les plages horaires standard du lycée.
#  Ex: "Créneau 1 : 7h30 → 9h30"
#      "Créneau 2 : 9h30 → 11h30"
#  Ces créneaux sont réutilisés pour tous les jours.
#  Table : emploi_du_temps_creneauhoraire
#
class CreneauHoraire(models.Model):
    """
    Plage horaire standard du lycée.
    Exemple : 7h30-9h30, 9h30-11h30, 14h-16h...
    """

    nom = models.CharField(
        max_length=50,
        verbose_name='Nom du créneau',
        help_text='Ex: Créneau 1, Matin 1, Après-midi 1'
    )

    heure_debut = models.TimeField(
        verbose_name='Heure de début'
    )
    # ↑ TimeField = une heure sans date (ex: 07:30:00)

    heure_fin = models.TimeField(
        verbose_name='Heure de fin'
    )

    ordre = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Ordre d\'affichage'
    )

    class Meta:
        verbose_name = 'Créneau horaire'
        verbose_name_plural = 'Créneaux horaires'
        ordering = ['ordre', 'heure_debut']

    def __str__(self):
        # Exemple : "Créneau 1 (07:30 - 09:30)"
        return (
            f"{self.nom} "
            f"({self.heure_debut.strftime('%H:%M')} - "
            f"{self.heure_fin.strftime('%H:%M')})"
        )
        # .strftime('%H:%M') = formate l'heure en "07:30"

    def clean(self):
        """Vérifie que l'heure de fin est après l'heure de début"""
        if self.heure_debut and self.heure_fin:
            if self.heure_fin <= self.heure_debut:
                raise ValidationError(
                    "L'heure de fin doit être après l'heure de début."
                )

    @property
    def duree_minutes(self):
        """Retourne la durée du créneau en minutes"""
        from datetime import datetime, date
        debut = datetime.combine(date.today(), self.heure_debut)
        fin   = datetime.combine(date.today(), self.heure_fin)
        return int((fin - debut).total_seconds() / 60)


# ============================================================
#  MODÈLE CRENEAU (le cœur de l'emploi du temps)
# ============================================================
#
#  Un Creneau = une case dans la grille de l'emploi du temps.
#
#  EXEMPLE CONCRET :
#  ─────────────────
#  Jour        : Lundi
#  Horaire     : 07:30 → 09:30
#  Matière     : Mathématiques
#  Enseignant  : M. Kaboré
#  Classe      : Terminale D
#  Salle       : Salle A1
#  Année       : 2024-2025
#
#  Table : emploi_du_temps_creneau
#
class Creneau(models.Model):

    JOURS_CHOIX = [
        (1, 'Lundi'),
        (2, 'Mardi'),
        (3, 'Mercredi'),
        (4, 'Jeudi'),
        (5, 'Vendredi'),
        (6, 'Samedi'),
    ]
    # ↑ On stocke un entier (1-6) en BDD, Django affiche le libellé

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    annee_scolaire = models.ForeignKey(
        AnneeScolaire,
        on_delete=models.CASCADE,
        related_name='creneaux',
        verbose_name='Année scolaire'
    )

    classe = models.ForeignKey(
        'eleves.Classe',
        # ↑ Référence vers le modèle Classe de l'app eleves
        #   On utilise une chaîne 'app.Modele' pour éviter
        #   les imports circulaires entre apps
        on_delete=models.CASCADE,
        related_name='creneaux',
        verbose_name='Classe'
    )

    matiere = models.ForeignKey(
        Matiere,
        on_delete=models.PROTECT,
        related_name='creneaux',
        verbose_name='Matière'
    )

    enseignant = models.ForeignKey(
        'personnel.Enseignant',
        on_delete=models.PROTECT,
        related_name='creneaux',
        verbose_name='Enseignant'
    )

    salle = models.ForeignKey(
        Salle,
        on_delete=models.PROTECT,
        related_name='creneaux',
        verbose_name='Salle',
        null=True,
        blank=True,
        # ↑ Une salle peut ne pas être définie (cours en plein air, sport...)
    )

    creneau_horaire = models.ForeignKey(
        CreneauHoraire,
        on_delete=models.PROTECT,
        related_name='creneaux',
        verbose_name='Horaire'
    )

    # ----------------------------------------------------------
    # CHAMPS PROPRES AU CRÉNEAU
    # ----------------------------------------------------------

    jour = models.PositiveSmallIntegerField(
        choices=JOURS_CHOIX,
        verbose_name='Jour'
    )

    est_actif = models.BooleanField(
        default=True,
        verbose_name='Actif',
        help_text='Décocher pour suspendre ce créneau sans le supprimer'
    )

    observations = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Observations',
        help_text='Ex: Cours dédoublé, salle exceptionnelle...'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    class Meta:
        verbose_name = 'Créneau'
        verbose_name_plural = 'Créneaux'
        ordering = ['jour', 'creneau_horaire__ordre']

        # Contraintes d'unicité pour éviter les conflits
        # Un enseignant ne peut pas être à deux endroits en même temps
        constraints = [
            models.UniqueConstraint(
                fields=['annee_scolaire', 'enseignant', 'jour', 'creneau_horaire'],
                name='unique_enseignant_creneau',
                # ↑ Erreur si on essaie de placer le même enseignant
                #   deux fois sur le même créneau
            ),
            models.UniqueConstraint(
                fields=['annee_scolaire', 'classe', 'jour', 'creneau_horaire'],
                name='unique_classe_creneau',
                # ↑ Erreur si une classe a deux cours en même temps
            ),
            models.UniqueConstraint(
                fields=['annee_scolaire', 'salle', 'jour', 'creneau_horaire'],
                name='unique_salle_creneau',
                condition=models.Q(salle__isnull=False),
                # ↑ condition : la contrainte ne s'applique que
                #   si une salle est définie (salle non nulle)
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_jour_display()} {self.creneau_horaire} — "
            f"{self.matiere.code} — {self.classe}"
        )

    # ----------------------------------------------------------
    # MÉTHODE DE DÉTECTION DE CONFLITS
    # ----------------------------------------------------------

    def detecter_conflits(self):
        """
        Vérifie si ce créneau entre en conflit avec des créneaux existants.

        Retourne une liste de conflits trouvés.
        Chaque conflit est un dictionnaire avec le type et le créneau en conflit.

        UTILISATION :
            creneau = Creneau(...)
            conflits = creneau.detecter_conflits()
            if conflits:
                for c in conflits:
                    print(c['message'])
        """
        conflits = []

        # Créneaux du même jour et même horaire (excluant ce créneau-ci)
        meme_moment = Creneau.objects.filter(
            annee_scolaire=self.annee_scolaire,
            jour=self.jour,
            creneau_horaire=self.creneau_horaire,
            est_actif=True,
        ).exclude(pk=self.pk)
        # ↑ .exclude(pk=self.pk) : exclut le créneau courant lui-même
        #   (important pour les modifications)

        # Conflit enseignant : déjà occupé à ce moment ?
        if meme_moment.filter(enseignant=self.enseignant).exists():
            conflits.append({
                'type': 'enseignant',
                'message': (
                    f"L'enseignant {self.enseignant} est déjà occupé "
                    f"le {self.get_jour_display()} à {self.creneau_horaire.heure_debut}."
                ),
                'creneau': meme_moment.filter(enseignant=self.enseignant).first(),
            })

        # Conflit classe : déjà en cours à ce moment ?
        if meme_moment.filter(classe=self.classe).exists():
            conflits.append({
                'type': 'classe',
                'message': (
                    f"La classe {self.classe} a déjà un cours "
                    f"le {self.get_jour_display()} à {self.creneau_horaire.heure_debut}."
                ),
                'creneau': meme_moment.filter(classe=self.classe).first(),
            })

        # Conflit salle : déjà occupée à ce moment ?
        if self.salle and meme_moment.filter(salle=self.salle).exists():
            conflits.append({
                'type': 'salle',
                'message': (
                    f"La salle {self.salle.nom} est déjà occupée "
                    f"le {self.get_jour_display()} à {self.creneau_horaire.heure_debut}."
                ),
                'creneau': meme_moment.filter(salle=self.salle).first(),
            })

        return conflits

    def clean(self):
        """
        Validation Django : appelée avant save().
        Vérifie les conflits et lève une erreur si nécessaire.
        """
        conflits = self.detecter_conflits()
        if conflits:
            messages_erreur = [c['message'] for c in conflits]
            raise ValidationError(messages_erreur)
