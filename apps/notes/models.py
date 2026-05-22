# ============================================================
#  apps/notes/models.py
#
#  SCHÉMA GLOBAL :
#
#  Periode (Trimestre 1, 2, 3)
#     │
#     ├── Note (élève X a eu 14/20 en Maths au Trim 1)
#     │
#     └── Bulletin (le bulletin de l'élève X pour le Trim 1)
#              │
#              └── LigneBulletin (une ligne par matière :
#                                  Maths : moy=14, rang=3, appréciation)
#
#  COMMENT FONCTIONNE LE CALCUL DE MOYENNE ?
#  ──────────────────────────────────────────
#  1. L'enseignant saisit des Notes (ex: 3 notes de Maths)
#  2. On calcule la moyenne de ces notes pour la période
#  3. Cette moyenne est stockée dans une LigneBulletin
#  4. La moyenne générale = somme(moy_matière × coeff) / somme(coeff)
#  5. Le Bulletin stocke la moyenne générale + le rang dans la classe
# ============================================================

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal


# ============================================================
#  MODÈLE PÉRIODE
# ============================================================
#
#  Représente une période d'évaluation : Trimestre ou Semestre.
#  Au lycée burkinabè : 3 trimestres par an.
#
#  Table : notes_periode
#
class Periode(models.Model):

    TYPE_CHOIX = [
        ('trimestre', 'Trimestre'),
        ('semestre',  'Semestre'),
    ]

    NUMERO_CHOIX = [
        (1, '1er'),
        (2, '2ème'),
        (3, '3ème'),
    ]

    annee_scolaire = models.ForeignKey(
        'core.AnneeScolaire',
        on_delete=models.CASCADE,
        related_name='periodes',
        verbose_name='Année scolaire'
    )

    type_periode = models.CharField(
        max_length=15,
        choices=TYPE_CHOIX,
        default='trimestre',
        verbose_name='Type'
    )

    numero = models.PositiveSmallIntegerField(
        choices=NUMERO_CHOIX,
        verbose_name='Numéro'
    )

    date_debut = models.DateField(verbose_name='Date de début')
    date_fin   = models.DateField(verbose_name='Date de fin')

    est_active = models.BooleanField(
        default=False,
        verbose_name='Période active',
        help_text='La période en cours de saisie des notes'
    )

    bulletins_publies = models.BooleanField(
        default=False,
        verbose_name='Bulletins publiés',
        help_text='Si coché, les parents et élèves peuvent voir les bulletins'
    )

    class Meta:
        verbose_name        = 'Période'
        verbose_name_plural = 'Périodes'
        ordering            = ['annee_scolaire__date_debut', 'numero']
        unique_together     = [('annee_scolaire', 'type_periode', 'numero')]

    def __str__(self):
        return (
            f"{self.get_numero_display()} {self.get_type_periode_display()} "
            f"— {self.annee_scolaire}"
        )

    def save(self, *args, **kwargs):
        """Une seule période active à la fois par année"""
        if self.est_active:
            Periode.objects.filter(
                annee_scolaire=self.annee_scolaire
            ).exclude(pk=self.pk).update(est_active=False)
        super().save(*args, **kwargs)

    @classmethod
    def get_active(cls):
        """Retourne la période active ou None"""
        return cls.objects.filter(est_active=True).first()


# ============================================================
#  MODÈLE NOTE
# ============================================================
#
#  Une note = un résultat d'un élève pour une évaluation donnée.
#  Un élève peut avoir plusieurs notes par matière par période
#  (contrôle 1, contrôle 2, devoir, composition...).
#
#  Table : notes_note
#
class Note(models.Model):

    TYPE_EVAL_CHOIX = [
        ('controle',     'Contrôle'),
        ('devoir',       'Devoir'),
        ('composition',  'Composition'),
        ('tp',           'Travaux Pratiques'),
        ('oral',         'Interrogation orale'),
        ('autre',        'Autre'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    eleve = models.ForeignKey(
        'eleves.Eleve',
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name='Élève'
    )

    matiere = models.ForeignKey(
        'emploi_du_temps.Matiere',
        on_delete=models.PROTECT,
        related_name='notes',
        verbose_name='Matière'
    )

    periode = models.ForeignKey(
        Periode,
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name='Période'
    )

    classe = models.ForeignKey(
        'eleves.Classe',
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name='Classe'
    )

    saisie_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notes_saisies',
        verbose_name='Saisie par'
    )

    # ----------------------------------------------------------
    # LA NOTE ELLE-MÊME
    # ----------------------------------------------------------

    valeur = models.DecimalField(
        # ↑ DecimalField : nombre décimal précis (pas de problèmes
        #   d'arrondi comme avec les float)
        max_digits=5,
        # ↑ max_digits=5 : maximum 5 chiffres au total
        decimal_places=2,
        # ↑ decimal_places=2 : 2 chiffres après la virgule
        #   Ex: 14.50, 8.75, 20.00
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('20.00')),
        ],
        verbose_name='Note'
    )

    note_sur = models.PositiveSmallIntegerField(
        default=20,
        verbose_name='Notée sur',
        help_text='La note maximale (généralement 20)'
    )

    coefficient = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Coefficient de l\'évaluation',
        help_text='Pour pondérer cette évaluation par rapport aux autres'
    )

    type_evaluation = models.CharField(
        max_length=20,
        choices=TYPE_EVAL_CHOIX,
        default='controle',
        verbose_name='Type d\'évaluation'
    )

    date_evaluation = models.DateField(
        default=timezone.now,
        verbose_name='Date de l\'évaluation'
    )

    observations = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Note'
        verbose_name_plural = 'Notes'
        ordering            = ['eleve__nom', 'matiere__nom', '-date_evaluation']

    def __str__(self):
        return (
            f"{self.eleve.nom_complet} — {self.matiere.code} — "
            f"{self.valeur}/{self.note_sur} ({self.periode})"
        )

    @property
    def valeur_sur_20(self):
        """Convertit la note sur 20 si elle est sur une autre base"""
        if self.note_sur == 20:
            return self.valeur
        return round((self.valeur / self.note_sur) * 20, 2)


# ============================================================
#  MODÈLE BULLETIN
# ============================================================
#
#  Le bulletin = le document officiel remis à l'élève.
#  Il contient la moyenne générale + le rang dans la classe.
#
#  Table : notes_bulletin
#
class Bulletin(models.Model):

    MENTION_CHOIX = [
        ('excellent',    'Excellent'),
        ('tres_bien',    'Très Bien'),
        ('bien',         'Bien'),
        ('assez_bien',   'Assez Bien'),
        ('passable',     'Passable'),
        ('insuffisant',  'Insuffisant'),
        ('tres_insuf',   'Très Insuffisant'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    eleve = models.ForeignKey(
        'eleves.Eleve',
        on_delete=models.CASCADE,
        related_name='bulletins',
        verbose_name='Élève'
    )

    classe = models.ForeignKey(
        'eleves.Classe',
        on_delete=models.CASCADE,
        related_name='bulletins',
        verbose_name='Classe'
    )

    periode = models.ForeignKey(
        Periode,
        on_delete=models.CASCADE,
        related_name='bulletins',
        verbose_name='Période'
    )

    # ----------------------------------------------------------
    # RÉSULTATS CALCULÉS
    # ----------------------------------------------------------

    moyenne_generale = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Moyenne générale'
    )

    rang = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Rang dans la classe'
    )

    effectif_classe = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Effectif de la classe'
    )

    mention = models.CharField(
        max_length=20,
        choices=MENTION_CHOIX,
        blank=True,
        verbose_name='Mention'
    )

    # ----------------------------------------------------------
    # APPRÉCIATIONS
    # ----------------------------------------------------------

    appreciation_conseil = models.TextField(
        blank=True,
        verbose_name='Appréciation du conseil de classe',
        help_text='Rédigée par le conseil de classe (professeurs réunis)'
    )

    # Décision du conseil de classe
    DECISION_CHOIX = [
        ('passage',    'Passage en classe supérieure'),
        ('redoublement','Redoublement'),
        ('en_attente', 'En attente'),
    ]
    decision = models.CharField(
        max_length=20,
        choices=DECISION_CHOIX,
        default='en_attente',
        blank=True,
        verbose_name='Décision du conseil'
    )

    # ----------------------------------------------------------
    # STATISTIQUES DE LA CLASSE (pour comparer)
    # ----------------------------------------------------------

    moyenne_classe    = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Moyenne de la classe')
    moyenne_max_classe = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Meilleure moyenne')
    moyenne_min_classe = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Moyenne la plus basse')

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    genere_le   = models.DateTimeField(auto_now=True)
    est_publie  = models.BooleanField(default=False, verbose_name='Publié')

    class Meta:
        verbose_name        = 'Bulletin'
        verbose_name_plural = 'Bulletins'
        ordering            = ['classe', 'eleve__nom']
        unique_together     = [('eleve', 'periode')]
        # ↑ Un seul bulletin par élève par période

    def __str__(self):
        return (
            f"Bulletin de {self.eleve.nom_complet} — "
            f"{self.periode} — Moy: {self.moyenne_generale or '?'}/20"
        )

    def get_mention_from_moyenne(self):
        """Calcule la mention à partir de la moyenne"""
        if not self.moyenne_generale:
            return ''
        moy = float(self.moyenne_generale)
        if moy >= 18:   return 'excellent'
        if moy >= 16:   return 'tres_bien'
        if moy >= 14:   return 'bien'
        if moy >= 12:   return 'assez_bien'
        if moy >= 10:   return 'passable'
        if moy >= 7:    return 'insuffisant'
        return 'tres_insuf'


# ============================================================
#  MODÈLE LIGNE DE BULLETIN
# ============================================================
#
#  Une ligne = les résultats d'un élève pour UNE matière.
#  Le bulletin contient autant de lignes que de matières.
#
#  Table : notes_lignebulletin
#
class LigneBulletin(models.Model):

    bulletin = models.ForeignKey(
        Bulletin,
        on_delete=models.CASCADE,
        related_name='lignes',
        verbose_name='Bulletin'
    )

    matiere = models.ForeignKey(
        'emploi_du_temps.Matiere',
        on_delete=models.PROTECT,
        related_name='lignes_bulletin',
        verbose_name='Matière'
    )

    # Résultats de l'élève
    moyenne = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Moyenne'
    )

    rang_matiere = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Rang dans la matière'
    )

    # Appréciation de l'enseignant pour cette matière
    appreciation = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Appréciation',
        help_text='Ex: Bon travail, Doit faire des efforts...'
    )

    # Statistiques de la classe pour cette matière
    moyenne_classe     = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    moyenne_max_classe = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    moyenne_min_classe = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name        = 'Ligne de bulletin'
        verbose_name_plural = 'Lignes de bulletin'
        unique_together     = [('bulletin', 'matiere')]
        ordering            = ['matiere__nom']

    def __str__(self):
        return f"{self.matiere.nom} : {self.moyenne or '—'}/20"

    @property
    def appreciation_auto(self):
        """Génère une appréciation automatique selon la moyenne"""
        if not self.moyenne:
            return ''
        moy = float(self.moyenne)
        if moy >= 18: return 'Excellent'
        if moy >= 16: return 'Très bien'
        if moy >= 14: return 'Bien'
        if moy >= 12: return 'Assez bien'
        if moy >= 10: return 'Passable'
        if moy >= 7:  return 'Insuffisant'
        return 'Très insuffisant'


# ============================================================
#  COEFFICIENTS PAR MATIÈRE ET PAR NIVEAU
# ============================================================
#
#  Permet de définir un coefficient différent pour chaque
#  matière selon le niveau (ex: Maths = 5 en 6ème, 7 en 1ère C)
#
#  null = matière non enseignée dans ce niveau
#
class CoefficientMatiere(models.Model):

    NIVEAU_CHOIX = [
        ('6EME',   '6ème'),
        ('5EME',   '5ème'),
        ('4EME',   '4ème'),
        ('3EME',   '3ème'),
        ('2NDE_A', '2nde A'),
        ('2NDE_B', '2nde B'),
        ('2NDE_C', '2nde C'),
        ('1ERE_A', '1ère A'),
        ('1ERE_B', '1ère B'),
        ('1ERE_C', '1ère C'),
        ('1ERE_D', '1ère D'),
        ('TLE_A',  'Tle A'),
        ('TLE_B',  'Tle B'),
        ('TLE_C',  'Tle C'),
        ('TLE_D',  'Tle D'),
    ]

    matiere = models.ForeignKey(
        'emploi_du_temps.Matiere',
        on_delete=models.CASCADE,
        related_name='coefficients_niveau',
        verbose_name='Matière',
    )

    niveau = models.CharField(
        max_length=10,
        choices=NIVEAU_CHOIX,
        verbose_name='Niveau',
    )

    coefficient = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Coefficient',
        help_text='Laisser vide si la matière n\'est pas enseignée dans ce niveau',
    )

    class Meta:
        verbose_name        = 'Coefficient par niveau'
        verbose_name_plural = 'Coefficients par niveau'
        unique_together     = [('matiere', 'niveau')]
        ordering            = ['matiere__nom', 'niveau']

    def __str__(self):
        coeff = self.coefficient if self.coefficient else '—'
        return f"{self.matiere.nom} — {self.get_niveau_display()} : {coeff}"

    @classmethod
    def get_coefficient(cls, matiere, niveau_nom):
        """
        Retourne le coefficient d'une matière pour un niveau donné.
        Retourne None si la matière n'est pas enseignée dans ce niveau.
        """
        try:
            obj = cls.objects.get(matiere=matiere, niveau=niveau_nom)
            return obj.coefficient
        except cls.DoesNotExist:
            return matiere.coefficient  # Fallback sur le coefficient par défaut
