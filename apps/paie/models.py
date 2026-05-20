# ============================================================
#  apps/paie/models.py
#
#  SCHÉMA GLOBAL DU MODULE PAIE :
#
#  RubriquePaie  (définitions : salaire base, prime, retenue...)
#       │
#       └──→ BulletinSalaire  (le bulletin mensuel d'un agent)
#                  │
#                  └──→ LigneBulletin  (une ligne par rubrique)
#                             ex: Salaire base : 150 000 FCFA
#                                 Indemnité logement : 20 000 FCFA
#                                 Retenue CNSS : -10 000 FCFA
#                                 ...
#                             ──────────────────────────────
#                             NET À PAYER : 160 000 FCFA
#
#  VirementSalaire : enregistre le paiement effectif
#
#  COMMENT FONCTIONNE LA PAIE ?
#  ──────────────────────────────
#  1. On définit les RubriquePaie (grille salariale du lycée)
#  2. Chaque mois, on génère un BulletinSalaire par agent
#  3. Le moteur de calcul (calculs.py) crée les LigneBulletin
#     en appliquant les règles (salaire base + primes - retenues
#     + heures supplémentaires éventuelles)
#  4. On valide et on enregistre le VirementSalaire
# ============================================================

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal


# ============================================================
#  MODÈLE RUBRIQUE DE PAIE
# ============================================================
#
#  Une rubrique = un élément du bulletin de salaire.
#  Ex : "Salaire de base", "Prime d'ancienneté",
#       "Retenue CNSS", "Indemnité de logement"...
#
#  Table : paie_rubriqueppaie
#
class RubriquePaie(models.Model):

    TYPE_CHOIX = [
        ('gain',    'Gain (s\'ajoute au salaire)'),
        ('retenue', 'Retenue (se déduit du salaire)'),
    ]

    MODE_CALCUL_CHOIX = [
        ('fixe',        'Montant fixe (FCFA)'),
        ('pourcentage', 'Pourcentage du salaire de base'),
        ('formule',     'Calculé automatiquement'),
    ]

    # ----------------------------------------------------------
    # IDENTIFICATION
    # ----------------------------------------------------------

    code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Code',
        help_text='Ex: SAL_BASE, PRIME_ANC, RET_CNSS...'
    )

    nom = models.CharField(
        max_length=100,
        verbose_name='Libellé',
        help_text='Ex: Salaire de base, Prime d\'ancienneté...'
    )

    type_rubrique = models.CharField(
        max_length=10,
        choices=TYPE_CHOIX,
        default='gain',
        verbose_name='Type'
    )

    # ----------------------------------------------------------
    # MODE DE CALCUL
    # ----------------------------------------------------------

    mode_calcul = models.CharField(
        max_length=15,
        choices=MODE_CALCUL_CHOIX,
        default='fixe',
        verbose_name='Mode de calcul'
    )

    montant_fixe = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Montant fixe (FCFA)',
        help_text='Utilisé si mode = Montant fixe'
    )

    taux_pourcentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0'),
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name='Taux (%)',
        help_text='Ex: 5.50 pour 5,5% du salaire de base'
    )

    # ----------------------------------------------------------
    # PARAMÈTRES
    # ----------------------------------------------------------

    est_imposable = models.BooleanField(
        default=True,
        verbose_name='Imposable',
        help_text='Cette rubrique est-elle soumise à l\'impôt ?'
    )

    est_soumis_cnss = models.BooleanField(
        default=True,
        verbose_name='Soumis à la CNSS'
    )

    ordre_affichage = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Ordre d\'affichage',
        help_text='Ordre dans lequel la rubrique apparaît sur le bulletin'
    )

    est_active = models.BooleanField(
        default=True,
        verbose_name='Active'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Rubrique de paie'
        verbose_name_plural = 'Rubriques de paie'
        ordering            = ['ordre_affichage', 'type_rubrique', 'nom']

    def __str__(self):
        signe = '+' if self.type_rubrique == 'gain' else '-'
        return f"[{signe}] {self.code} — {self.nom}"

    def calculer_montant(self, salaire_base):
        """
        Calcule le montant de cette rubrique pour un salaire de base donné.

        PARAMÈTRE :
            salaire_base : Decimal — le salaire de base de l'agent

        RETOURNE :
            Decimal — le montant calculé (toujours positif,
            le signe +/- est géré par type_rubrique)

        UTILISATION :
            rubrique = RubriquePaie.objects.get(code='PRIME_ANC')
            montant = rubrique.calculer_montant(Decimal('150000'))
            → ex: Decimal('7500') si taux = 5%
        """
        if self.mode_calcul == 'fixe':
            return self.montant_fixe

        elif self.mode_calcul == 'pourcentage':
            return (salaire_base * self.taux_pourcentage / 100).quantize(
                Decimal('1')  # Arrondi à l'unité (FCFA entier)
            )

        # mode_calcul == 'formule' : calculé dans calculs.py
        return Decimal('0')


# ============================================================
#  MODÈLE BULLETIN DE SALAIRE
# ============================================================
#
#  Le bulletin mensuel d'un agent.
#  Contient le résumé financier du mois.
#
#  Table : paie_bulletinsalaire
#
class BulletinSalaire(models.Model):

    STATUT_CHOIX = [
        ('brouillon', 'Brouillon'),
        ('valide',    'Validé'),
        ('paye',      'Payé'),
        ('annule',    'Annulé'),
    ]

    MOIS_CHOIX = [
        (1,  'Janvier'),   (2,  'Février'),  (3,  'Mars'),
        (4,  'Avril'),     (5,  'Mai'),      (6,  'Juin'),
        (7,  'Juillet'),   (8,  'Août'),     (9,  'Septembre'),
        (10, 'Octobre'),   (11, 'Novembre'), (12, 'Décembre'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    # L'agent peut être un enseignant ou un personnel administratif
    # On utilise deux FK optionnels (un seul est rempli)
    enseignant = models.ForeignKey(
        'personnel.Enseignant',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bulletins_salaire',
        verbose_name='Enseignant'
    )

    personnel_admin = models.ForeignKey(
        'personnel.PersonnelAdmin',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bulletins_salaire',
        verbose_name='Personnel administratif'
    )

    annee_scolaire = models.ForeignKey(
        'core.AnneeScolaire',
        on_delete=models.PROTECT,
        related_name='bulletins_salaire',
        verbose_name='Année scolaire'
    )

    # ----------------------------------------------------------
    # PÉRIODE
    # ----------------------------------------------------------

    mois = models.PositiveSmallIntegerField(
        choices=MOIS_CHOIX,
        verbose_name='Mois'
    )

    annee = models.PositiveSmallIntegerField(
        verbose_name='Année',
        help_text='Ex: 2024'
    )

    # ----------------------------------------------------------
    # MONTANTS CALCULÉS (résumé du bulletin)
    # ----------------------------------------------------------

    salaire_base = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Salaire de base (FCFA)'
    )

    total_gains = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Total des gains (FCFA)'
    )

    total_retenues = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Total des retenues (FCFA)'
    )

    net_a_payer = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Net à payer (FCFA)'
    )

    # Heures supplémentaires (spécifique aux enseignants)
    nb_heures_sup = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Nombre d\'heures supplémentaires'
    )

    montant_heures_sup = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Montant heures sup (FCFA)'
    )

    # Retenues pour absences non justifiées
    nb_jours_absence = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Jours d\'absence non justifiés'
    )

    montant_retenue_absence = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Retenue pour absences (FCFA)'
    )

    # ----------------------------------------------------------
    # STATUT ET WORKFLOW
    # ----------------------------------------------------------

    statut = models.CharField(
        max_length=15,
        choices=STATUT_CHOIX,
        default='brouillon',
        verbose_name='Statut'
    )

    genere_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bulletins_generes',
        verbose_name='Généré par'
    )

    valide_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bulletins_valides',
        verbose_name='Validé par'
    )

    date_validation = models.DateTimeField(
        null=True, blank=True,
        verbose_name='Date de validation'
    )

    observations = models.TextField(
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        verbose_name        = 'Bulletin de salaire'
        verbose_name_plural = 'Bulletins de salaire'
        ordering            = ['-annee', '-mois']
        constraints = [
            # Un seul bulletin par agent par mois
            models.UniqueConstraint(
                fields=['enseignant', 'mois', 'annee'],
                condition=models.Q(enseignant__isnull=False),
                name='unique_bulletin_enseignant'
            ),
            models.UniqueConstraint(
                fields=['personnel_admin', 'mois', 'annee'],
                condition=models.Q(personnel_admin__isnull=False),
                name='unique_bulletin_admin'
            ),
        ]

    def __str__(self):
        agent = self.enseignant or self.personnel_admin
        return (
            f"{agent} — {self.get_mois_display()} {self.annee} "
            f"— {self.net_a_payer:,.0f} FCFA"
        )

    @property
    def agent(self):
        """Retourne l'agent (enseignant ou personnel admin)"""
        return self.enseignant or self.personnel_admin

    @property
    def nom_agent(self):
        agent = self.agent
        return agent.nom_complet if agent else '—'

    @property
    def periode_label(self):
        """Ex: 'Octobre 2024'"""
        return f"{self.get_mois_display()} {self.annee}"

    def valider(self, user):
        """Valide le bulletin (prêt pour paiement)"""
        self.statut          = 'valide'
        self.valide_par      = user
        self.date_validation = timezone.now()
        self.save()

    def marquer_paye(self):
        """Marque le bulletin comme payé"""
        self.statut = 'paye'
        self.save()


# ============================================================
#  MODÈLE LIGNE DE BULLETIN
# ============================================================
#
#  Une ligne = une rubrique appliquée au bulletin.
#  Ex : "Salaire de base : 150 000 FCFA"
#       "Prime ancienneté : +7 500 FCFA"
#       "Retenue CNSS : -10 500 FCFA"
#
#  Table : paie_lignebulletin
#
class LigneBulletin(models.Model):

    bulletin = models.ForeignKey(
        BulletinSalaire,
        on_delete=models.CASCADE,
        related_name='lignes',
        verbose_name='Bulletin'
    )

    rubrique = models.ForeignKey(
        RubriquePaie,
        on_delete=models.PROTECT,
        related_name='lignes',
        verbose_name='Rubrique'
    )

    # Le montant calculé pour ce bulletin précis
    # (peut différer du montant fixe de la rubrique si personnalisé)
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Montant (FCFA)'
    )

    # Description optionnelle (ex: "5 heures sup × 3 000 FCFA")
    detail_calcul = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Détail du calcul'
    )

    class Meta:
        verbose_name        = 'Ligne de bulletin'
        verbose_name_plural = 'Lignes de bulletin'
        ordering            = ['rubrique__ordre_affichage']
        unique_together     = [('bulletin', 'rubrique')]

    def __str__(self):
        signe = '+' if self.rubrique.type_rubrique == 'gain' else '-'
        return f"{self.rubrique.nom} : {signe}{self.montant:,.0f} FCFA"

    @property
    def est_gain(self):
        return self.rubrique.type_rubrique == 'gain'

    @property
    def montant_signe(self):
        """Retourne le montant avec son signe (+/-) selon le type"""
        if self.rubrique.type_rubrique == 'retenue':
            return -self.montant
        return self.montant


# ============================================================
#  MODÈLE VIREMENT SALAIRE
# ============================================================
#
#  Enregistre le paiement effectif d'un bulletin.
#  Un virement peut couvrir plusieurs bulletins (paiement groupé).
#
#  Table : paie_virementsalaire
#
class VirementSalaire(models.Model):

    MODE_PAIEMENT_CHOIX = [
        ('virement',  'Virement bancaire'),
        ('especes',   'Espèces'),
        ('cheque',    'Chèque'),
        ('mobile',    'Mobile Money'),
    ]

    STATUT_CHOIX = [
        ('en_attente', 'En attente'),
        ('effectue',   'Effectué'),
        ('rejete',     'Rejeté'),
    ]

    # Bulletins couverts par ce virement
    bulletins = models.ManyToManyField(
        BulletinSalaire,
        related_name='virements',
        verbose_name='Bulletins couverts'
    )

    date_virement = models.DateField(
        default=timezone.now,
        verbose_name='Date du virement'
    )

    montant_total = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Montant total (FCFA)'
    )

    mode_paiement = models.CharField(
        max_length=15,
        choices=MODE_PAIEMENT_CHOIX,
        default='virement',
        verbose_name='Mode de paiement'
    )

    statut = models.CharField(
        max_length=15,
        choices=STATUT_CHOIX,
        default='en_attente',
        verbose_name='Statut'
    )

    reference = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Référence',
        help_text='Numéro de virement bancaire, référence chèque...'
    )

    observations = models.TextField(
        blank=True,
        verbose_name='Observations'
    )

    effectue_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='virements_effectues',
        verbose_name='Effectué par'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Virement de salaire'
        verbose_name_plural = 'Virements de salaire'
        ordering            = ['-date_virement']

    def __str__(self):
        return (
            f"Virement du {self.date_virement.strftime('%d/%m/%Y')} — "
            f"{self.montant_total:,.0f} FCFA ({self.get_statut_display()})"
        )
