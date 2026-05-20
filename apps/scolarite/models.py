# ============================================================
#  apps/scolarite/models.py
#
#  SCHÉMA GLOBAL :
#
#  TarifScolarite  (grille des tarifs par niveau/année)
#       │
#       └──→ FraisScolarite  (ce que doit payer UN élève)
#                  │
#                  ├──→ Paiement  (versements effectués)
#                  │         └──→ Recu  (reçu PDF généré)
#                  │
#                  └──→ Echeancier  (plan de paiement en tranches)
#
#  COMMENT ÇA MARCHE ?
#  ────────────────────
#  1. On définit les TarifScolarite par niveau (ex: Terminale = 85 000 FCFA)
#  2. À l'inscription de l'élève, on crée automatiquement son FraisScolarite
#  3. Les parents effectuent des Paiements partiels ou complets
#  4. Le système suit le solde restant et génère des relances
# ============================================================

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal


# ============================================================
#  MODÈLE TARIF DE SCOLARITÉ
# ============================================================
#
#  Définit le montant à payer par niveau et par année scolaire.
#  Ex : Terminale 2024-2025 → 85 000 FCFA
#
#  Table : scolarite_tarifscolarite
#
class TarifScolarite(models.Model):

    annee_scolaire = models.ForeignKey(
        'core.AnneeScolaire',
        on_delete=models.PROTECT,
        related_name='tarifs',
        verbose_name='Année scolaire'
    )

    niveau = models.ForeignKey(
        'eleves.Niveau',
        on_delete=models.PROTECT,
        related_name='tarifs',
        verbose_name='Niveau'
    )

    montant_total = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('0'))],
        verbose_name='Montant total (FCFA)',
        help_text='Frais de scolarité annuels pour ce niveau'
    )

    # Possibilité de payer en tranches
    nb_tranches = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Nombre de tranches',
        help_text='1 = paiement en une fois, 3 = en 3 tranches'
    )

    # Frais d'inscription (payables à l'entrée, non remboursables)
    frais_inscription = models.DecimalField(
        max_digits=8,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Frais d\'inscription (FCFA)'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Description',
        help_text='Ce qui est inclus dans ces frais'
    )

    class Meta:
        verbose_name        = 'Tarif de scolarité'
        verbose_name_plural = 'Tarifs de scolarité'
        unique_together     = [('annee_scolaire', 'niveau')]
        ordering            = ['annee_scolaire', 'niveau__ordre']

    def __str__(self):
        return (
            f"{self.niveau} — {self.annee_scolaire} — "
            f"{int(self.montant_total):,} FCFA".replace(',', ' ')
        )

    @property
    def montant_par_tranche(self):
        """Montant de chaque tranche"""
        if self.nb_tranches <= 0:
            return self.montant_total
        return (self.montant_total / self.nb_tranches).quantize(Decimal('1'))


# ============================================================
#  MODÈLE FRAIS DE SCOLARITÉ
# ============================================================
#
#  Le compte de scolarité d'UN élève pour UNE année.
#  Centralise tout ce que l'élève doit payer et ce qu'il a payé.
#
#  Table : scolarite_fraisscolarite
#
class FraisScolarite(models.Model):

    STATUT_CHOIX = [
        ('non_paye',        'Non payé'),
        ('partiel',         'Partiellement payé'),
        ('solde',           'Soldé (payé en totalité)'),
        ('exonere',         'Exonéré'),
        ('en_contentieux',  'En contentieux'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    eleve = models.ForeignKey(
        'eleves.Eleve',
        on_delete=models.PROTECT,
        related_name='frais_scolarite',
        verbose_name='Élève'
    )

    annee_scolaire = models.ForeignKey(
        'core.AnneeScolaire',
        on_delete=models.PROTECT,
        related_name='frais_scolarite',
        verbose_name='Année scolaire'
    )

    tarif = models.ForeignKey(
        TarifScolarite,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='frais',
        verbose_name='Tarif appliqué'
    )

    # ----------------------------------------------------------
    # MONTANTS
    # ----------------------------------------------------------

    montant_du = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        verbose_name='Montant dû (FCFA)',
        help_text='Peut différer du tarif (remise, exonération partielle...)'
    )

    montant_paye = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Montant payé (FCFA)'
    )

    remise = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=Decimal('0'),
        verbose_name='Remise accordée (FCFA)',
        help_text='Réduction accordée (boursier, indigent...)'
    )

    # ----------------------------------------------------------
    # STATUT ET SUIVI
    # ----------------------------------------------------------

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='non_paye',
        verbose_name='Statut'
    )

    motif_exoneration = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Motif d\'exonération / remise'
    )

    date_limite = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date limite de paiement'
    )

    # Suivi des relances envoyées
    nb_relances = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Nombre de relances envoyées'
    )

    derniere_relance = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de la dernière relance'
    )

    observations = models.TextField(
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        verbose_name        = 'Frais de scolarité'
        verbose_name_plural = 'Frais de scolarité'
        unique_together     = [('eleve', 'annee_scolaire')]
        ordering            = ['-annee_scolaire__date_debut', 'eleve__nom']

    def __str__(self):
        return (
            f"{self.eleve.nom_complet} — {self.annee_scolaire} — "
            f"{self.get_statut_display()}"
        )

    # ----------------------------------------------------------
    # PROPRIÉTÉS CALCULÉES
    # ----------------------------------------------------------

    @property
    def solde_restant(self):
        """Montant encore dû après déduction des paiements et remises"""
        return max(
            Decimal('0'),
            self.montant_du - self.montant_paye - self.remise
        )

    @property
    def est_solde(self):
        """True si tout a été payé"""
        return self.solde_restant == 0

    @property
    def taux_paiement(self):
        """Pourcentage payé (0 à 100)"""
        if self.montant_du <= 0:
            return 100
        return round(
            float(self.montant_paye + self.remise) / float(self.montant_du) * 100,
            1
        )

    @property
    def est_en_retard(self):
        """True si la date limite est dépassée et non soldé"""
        if not self.date_limite:
            return False
        return (
            timezone.now().date() > self.date_limite
            and not self.est_solde
            and self.statut != 'exonere'
        )

    def mettre_a_jour_statut(self):
        """
        Recalcule et met à jour le statut automatiquement.
        À appeler après chaque paiement.
        """
        if self.statut == 'exonere':
            return  # Statut manuel, on ne le change pas

        if self.est_solde:
            self.statut = 'solde'
        elif self.montant_paye > 0:
            self.statut = 'partiel'
        else:
            self.statut = 'non_paye'

        self.save(update_fields=['statut'])


# ============================================================
#  MODÈLE PAIEMENT
# ============================================================
#
#  Un versement effectué par un parent pour les frais de scolarité.
#  Plusieurs paiements peuvent être liés à un même FraisScolarite.
#
#  Table : scolarite_paiement
#
class Paiement(models.Model):

    MODE_PAIEMENT_CHOIX = [
        ('especes',      'Espèces'),
        ('virement',     'Virement bancaire'),
        ('cheque',       'Chèque'),
        ('mobile',       'Mobile Money (Moov/Orange)'),
        ('coris_money',  'Coris Money'),
        ('orange_money', 'Orange Money'),
    ]

    frais = models.ForeignKey(
        FraisScolarite,
        on_delete=models.PROTECT,
        related_name='paiements',
        verbose_name='Frais de scolarité'
    )

    montant = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        validators=[MinValueValidator(Decimal('1'))],
        verbose_name='Montant (FCFA)'
    )

    mode_paiement = models.CharField(
        max_length=15,
        choices=MODE_PAIEMENT_CHOIX,
        default='especes',
        verbose_name='Mode de paiement'
    )

    date_paiement = models.DateField(
        default=timezone.now,
        verbose_name='Date du paiement'
    )

    reference = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Référence',
        help_text='Numéro de reçu, référence Mobile Money...'
    )

    numero_recu = models.CharField(
        max_length=20,
        blank=True,
        unique=True,
        verbose_name='Numéro de reçu'
    )

    encaisse_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='paiements_encaisses',
        verbose_name='Encaissé par'
    )

    observations = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Paiement'
        verbose_name_plural = 'Paiements'
        ordering            = ['-date_paiement', '-created_at']

    def __str__(self):
        return (
            f"Paiement {self.numero_recu} — "
            f"{self.frais.eleve.nom_complet} — "
            f"{int(self.montant):,} FCFA".replace(',', ' ')
        )

    def save(self, *args, **kwargs):
        """
        À la sauvegarde :
        1. Génère le numéro de reçu si vide
        2. Met à jour le montant payé dans FraisScolarite
        3. Recalcule le statut
        """
        # Génère le numéro de reçu
        if not self.numero_recu:
            annee = timezone.now().year
            count = Paiement.objects.filter(
                numero_recu__startswith=f'R{annee}-'
            ).count()
            self.numero_recu = f'R{annee}-{str(count + 1).zfill(5)}'

        super().save(*args, **kwargs)

        # Met à jour le total payé dans FraisScolarite
        total_paye = self.frais.paiements.aggregate(
            total=models.Sum('montant')
        )['total'] or Decimal('0')

        self.frais.montant_paye = total_paye
        self.frais.save(update_fields=['montant_paye'])

        # Recalcule le statut
        self.frais.mettre_a_jour_statut()


# ============================================================
#  MODÈLE ÉCHÉANCIER
# ============================================================
#
#  Plan de paiement en tranches pour un élève.
#  Ex : Tranche 1 : 30 000 FCFA avant le 15/10
#       Tranche 2 : 30 000 FCFA avant le 15/01
#       Tranche 3 : 25 000 FCFA avant le 15/04
#
#  Table : scolarite_echeancier
#
class Echeancier(models.Model):

    STATUT_CHOIX = [
        ('en_attente', 'En attente'),
        ('paye',       'Payé'),
        ('en_retard',  'En retard'),
    ]

    frais = models.ForeignKey(
        FraisScolarite,
        on_delete=models.CASCADE,
        related_name='echeances',
        verbose_name='Frais de scolarité'
    )

    numero_tranche = models.PositiveSmallIntegerField(
        verbose_name='Numéro de tranche'
    )

    montant = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        verbose_name='Montant de la tranche (FCFA)'
    )

    date_echeance = models.DateField(
        verbose_name='Date d\'échéance'
    )

    statut = models.CharField(
        max_length=15,
        choices=STATUT_CHOIX,
        default='en_attente',
        verbose_name='Statut'
    )

    class Meta:
        verbose_name        = 'Échéance'
        verbose_name_plural = 'Échéancier'
        ordering            = ['frais', 'numero_tranche']
        unique_together     = [('frais', 'numero_tranche')]

    def __str__(self):
        return (
            f"Tranche {self.numero_tranche} — "
            f"{self.frais.eleve.nom_complet} — "
            f"{int(self.montant):,} FCFA — "
            f"{self.date_echeance.strftime('%d/%m/%Y')}".replace(',', ' ')
        )

    @property
    def est_en_retard(self):
        return (
            self.statut == 'en_attente'
            and timezone.now().date() > self.date_echeance
        )


# ============================================================
#  SIGNAUX — Recalcul automatique après suppression
# ============================================================
#
#  Problème sans ces signaux :
#  Si on supprime un Paiement via l'admin Django,
#  le montant_paye de FraisScolarite n'est pas mis à jour
#  car seul save() est overridé, pas delete().
#
#  Solution : signal post_delete qui recalcule tout.
#

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


@receiver(post_delete, sender=Paiement)
def recalculer_apres_suppression(sender, instance, **kwargs):
    """
    Appelé automatiquement quand un Paiement est supprimé.
    Recalcule le montant_paye et le statut du compte de scolarité.
    """
    try:
        frais = instance.frais

        # Recalcule le total payé depuis les paiements restants
        total_paye = frais.paiements.aggregate(
            total=models.Sum('montant')
        )['total'] or Decimal('0')

        frais.montant_paye = total_paye
        frais.save(update_fields=['montant_paye'])

        # Recalcule le statut (solde / partiel / non_paye)
        frais.mettre_a_jour_statut()

    except FraisScolarite.DoesNotExist:
        pass
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(
            f"Erreur recalcul après suppression paiement: {e}"
        )
