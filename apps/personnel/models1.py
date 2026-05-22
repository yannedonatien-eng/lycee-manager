# ============================================================
#  apps/personnel/models.py
#
#  SCHÉMA DES MODÈLES :
#
#  User (core) ──────── Enseignant ──── Contrat
#                │                └─── Attribution (matières/classes)
#                └────── PersonnelAdmin ── Contrat
#                              └───────── CongeAbsence
#
#  DISTINCTION IMPORTANTE :
#  ─────────────────────────
#  • Enseignant   : donne des cours, a un quota d'heures,
#                   ses heures sup sont payées différemment
#  • PersonnelAdmin : censeur, DAF, surveillant, secrétaire...
#                     pas de cours, salaire fixe
# ============================================================

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.core.models import User


# ============================================================
#  MODÈLE CATEGORIE PROFESSIONNELLE
# ============================================================
#
#  La catégorie détermine l'échelle de salaire.
#  Ex : Professeur certifié cat A, Surveillant cat B...
#
#  Table : personnel_categorie
#
class Categorie(models.Model):

    TYPE_CHOIX = [
        ('enseignant',  'Personnel enseignant'),
        ('administratif','Personnel administratif'),
        ('technique',   'Personnel technique'),
        ('ouvrier',     'Personnel ouvrier'),
    ]

    nom = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nom de la catégorie',
        help_text='Ex: Professeur Certifié, Professeur BEPC...'
    )

    type_personnel = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        default='enseignant',
        verbose_name='Type de personnel'
    )

    # Salaire de base associé à cette catégorie (en FCFA)
    salaire_base = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        # ↑ decimal_places=0 : pas de centimes pour le FCFA
        default=0,
        verbose_name='Salaire de base (FCFA)',
        help_text='Salaire de base mensuel brut pour cette catégorie'
    )

    # Quota d'heures hebdomadaires réglementaires
    heures_reglementaires = models.PositiveSmallIntegerField(
        default=18,
        verbose_name='Heures réglementaires / semaine',
        help_text='Au-delà : heures supplémentaires payées'
    )

    class Meta:
        verbose_name        = 'Catégorie professionnelle'
        verbose_name_plural = 'Catégories professionnelles'
        ordering            = ['type_personnel', 'nom']

    def __str__(self):
        return f"{self.nom} ({self.get_type_personnel_display()})"


# ============================================================
#  MODÈLE ENSEIGNANT
# ============================================================
#
#  Un enseignant = un membre du personnel qui donne des cours.
#  Il est lié à un compte User pour se connecter au système.
#
#  Table : personnel_enseignant
#
class Enseignant(models.Model):

    STATUT_CHOIX = [
        ('actif',       'En activité'),
        ('conge',       'En congé'),
        ('suspendu',    'Suspendu'),
        ('retraite',    'À la retraite'),
        ('demissionne', 'Démissionné'),
    ]

    DIPLOME_CHOIX = [
        ('bac',      'Baccalauréat'),
        ('deug',     'DEUG / Licence 2'),
        ('licence',  'Licence'),
        ('master',   'Master'),
        ('doctorat', 'Doctorat'),
        ('capes',    'CAPES / CAPEM'),
        ('autre',    'Autre'),
    ]

    # ----------------------------------------------------------
    # LIEN AVEC LE COMPTE UTILISATEUR
    # ----------------------------------------------------------

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='enseignant_profil',
        verbose_name='Compte utilisateur'
    )

    # ----------------------------------------------------------
    # IDENTITÉ PROFESSIONNELLE
    # ----------------------------------------------------------

    matricule = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Matricule',
        help_text='Ex: ENS-2024-001'
    )

    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='enseignants',
        verbose_name='Catégorie professionnelle'
    )

    specialite = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Spécialité / Matière principale',
        help_text='Ex: Mathématiques, Physique-Chimie...'
    )

    matieres = models.ManyToManyField(
        'emploi_du_temps.Matiere',
        blank=True,
        related_name='enseignants',
        verbose_name='Matières enseignées',
        help_text='Toutes les matières que cet enseignant peut enseigner'
    )

    diplome = models.CharField(
        max_length=20,
        choices=DIPLOME_CHOIX,
        blank=True,
        verbose_name='Diplôme le plus élevé'
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='actif',
        verbose_name='Statut'
    )

    # ----------------------------------------------------------
    # DATES IMPORTANTES
    # ----------------------------------------------------------

    date_prise_service = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de prise de service',
        help_text='Date d\'entrée dans l\'établissement'
    )

    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de naissance'
    )

    # ----------------------------------------------------------
    # INFORMATIONS BANCAIRES (pour la paie)
    # ----------------------------------------------------------

    banque = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Banque'
    )

    numero_compte = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Numéro de compte bancaire'
    )

    # ----------------------------------------------------------
    # QUOTAS D'HEURES
    # ----------------------------------------------------------

    heures_semaine = models.PositiveSmallIntegerField(
        default=18,
        verbose_name='Heures hebdomadaires',
        help_text='Nombre total d\'heures de cours par semaine (réel)'
    )

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    photo = models.ImageField(
        upload_to='personnel/photos/',
        blank=True,
        null=True,
        verbose_name='Photo'
    )

    observations = models.TextField(
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Enseignant'
        verbose_name_plural = 'Enseignants'
        ordering            = ['user__last_name', 'user__first_name']

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.matricule})"

    def save(self, *args, **kwargs):
        """Génère le matricule automatiquement si vide"""
        if not self.matricule:
            annee  = timezone.now().year
            count  = Enseignant.objects.filter(
                matricule__startswith=f'ENS-{annee}-'
            ).count()
            self.matricule = f'ENS-{annee}-{str(count + 1).zfill(3)}'
        super().save(*args, **kwargs)

    @property
    def nom_complet(self):
        return self.user.get_full_name()

    @property
    def anciennete_annees(self):
        """Nombre d'années depuis la prise de service"""
        if not self.date_prise_service:
            return 0
        today = timezone.now().date()
        return today.year - self.date_prise_service.year

    @property
    def heures_sup_semaine(self):
        """
        Nombre d'heures supplémentaires par semaine.
        Heures réglementaires définies dans la catégorie.
        """
        if not self.categorie:
            return 0
        reglementaire = self.categorie.heures_reglementaires
        return max(0, self.heures_semaine - reglementaire)


# ============================================================
#  MODÈLE PERSONNEL ADMINISTRATIF
# ============================================================
#
#  Personnel non-enseignant : censeur, DAF, secrétaire,
#  surveillant, bibliothécaire, agent de sécurité...
#
#  Table : personnel_personneladmin
#
class PersonnelAdmin(models.Model):

    POSTE_CHOIX = [
        ('censeur',         'Censeur'),
        ('daf',             'Directeur Administratif et Financier'),
        ('secretaire',      'Secrétaire'),
        ('surveillant',     'Surveillant'),
        ('bibliothecaire',  'Bibliothécaire'),
        ('comptable',       'Comptable'),
        ('agent_saisie',    'Agent de saisie'),
        ('agent_securite',  'Agent de sécurité'),
        ('agent_entretien', 'Agent d\'entretien'),
        ('autre',           'Autre'),
    ]

    STATUT_CHOIX = [
        ('actif',       'En activité'),
        ('conge',       'En congé'),
        ('suspendu',    'Suspendu'),
        ('retraite',    'À la retraite'),
        ('demissionne', 'Démissionné'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='admin_profil',
        verbose_name='Compte utilisateur'
    )

    matricule = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Matricule'
    )

    poste = models.CharField(
        max_length=30,
        choices=POSTE_CHOIX,
        verbose_name='Poste occupé'
    )

    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='personnel_admin',
        verbose_name='Catégorie'
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='actif',
        verbose_name='Statut'
    )

    date_prise_service = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de prise de service'
    )

    date_naissance = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de naissance'
    )

    banque        = models.CharField(max_length=100, blank=True, verbose_name='Banque')
    numero_compte = models.CharField(max_length=30,  blank=True, verbose_name='N° de compte')
    observations  = models.TextField(blank=True, verbose_name='Observations')
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Personnel administratif'
        verbose_name_plural = 'Personnel administratif'
        ordering            = ['user__last_name', 'user__first_name']

    def __str__(self):
        return (
            f"{self.user.get_full_name()} "
            f"({self.get_poste_display()})"
        )

    def save(self, *args, **kwargs):
        if not self.matricule:
            annee  = timezone.now().year
            count  = PersonnelAdmin.objects.filter(
                matricule__startswith=f'ADM-{annee}-'
            ).count()
            self.matricule = f'ADM-{annee}-{str(count + 1).zfill(3)}'
        super().save(*args, **kwargs)

    @property
    def nom_complet(self):
        return self.user.get_full_name()

    @property
    def anciennete_annees(self):
        if not self.date_prise_service:
            return 0
        return timezone.now().year - self.date_prise_service.year


# ============================================================
#  MODÈLE CONTRAT
# ============================================================
#
#  Représente le contrat de travail d'un membre du personnel.
#  Un agent peut avoir plusieurs contrats (renouvellements).
#
#  Table : personnel_contrat
#
class Contrat(models.Model):

    TYPE_CHOIX = [
        ('cdi',       'CDI — Contrat à Durée Indéterminée'),
        ('cdd',       'CDD — Contrat à Durée Déterminée'),
        ('vacataire', 'Vacataire'),
        ('stagiaire', 'Stagiaire'),
        ('fonctionnaire','Fonctionnaire détaché'),
    ]

    STATUT_CHOIX = [
        ('actif',   'En cours'),
        ('expire',  'Expiré'),
        ('resilie', 'Résilié'),
    ]

    # Un contrat appartient soit à un enseignant, soit au personnel admin
    # On utilise deux ForeignKey optionnels (un seul sera rempli)
    enseignant = models.ForeignKey(
        Enseignant,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='contrats',
        verbose_name='Enseignant'
    )

    personnel_admin = models.ForeignKey(
        PersonnelAdmin,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='contrats',
        verbose_name='Personnel administratif'
    )

    type_contrat = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        default='cdi',
        verbose_name='Type de contrat'
    )

    date_debut = models.DateField(verbose_name='Date de début')
    date_fin   = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date de fin',
        help_text='Laisser vide pour un CDI'
    )

    statut = models.CharField(
        max_length=10,
        choices=STATUT_CHOIX,
        default='actif',
        verbose_name='Statut'
    )

    salaire_contractuel = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        default=0,
        verbose_name='Salaire contractuel (FCFA)'
    )

    document = models.FileField(
        upload_to='contrats/%Y/',
        blank=True,
        null=True,
        verbose_name='Document du contrat (PDF)'
    )

    observations = models.TextField(blank=True, verbose_name='Observations')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Contrat'
        verbose_name_plural = 'Contrats'
        ordering            = ['-date_debut']

    def __str__(self):
        agent = self.enseignant or self.personnel_admin
        return (
            f"{agent} — {self.get_type_contrat_display()} "
            f"({self.date_debut} → {self.date_fin or '∞'})"
        )

    @property
    def est_actif(self):
        """Vérifie si le contrat est en cours"""
        if self.statut != 'actif':
            return False
        if self.date_fin and self.date_fin < timezone.now().date():
            return False
        return True

    @property
    def jours_restants(self):
        """Nombre de jours avant expiration du contrat"""
        if not self.date_fin:
            return None
        delta = self.date_fin - timezone.now().date()
        return delta.days


# ============================================================
#  MODÈLE CONGÉ / ABSENCE DU PERSONNEL
# ============================================================
#
#  Gère les congés et absences du personnel (enseignants
#  et administratifs).
#
#  Table : personnel_congeabsence
#
class CongeAbsence(models.Model):

    TYPE_CHOIX = [
        ('conge_annuel',    'Congé annuel'),
        ('conge_maladie',   'Congé maladie'),
        ('conge_maternite', 'Congé maternité'),
        ('conge_paternite', 'Congé paternité'),
        ('absence_autorisee','Absence autorisée'),
        ('absence_non_auth', 'Absence non autorisée'),
        ('mission',         'Mission officielle'),
        ('formation',       'Formation'),
    ]

    STATUT_CHOIX = [
        ('en_attente', 'En attente de validation'),
        ('approuve',   'Approuvé'),
        ('refuse',     'Refusé'),
        ('annule',     'Annulé'),
    ]

    # L'agent peut être un enseignant ou un personnel admin
    enseignant = models.ForeignKey(
        Enseignant,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='conges',
        verbose_name='Enseignant'
    )

    personnel_admin = models.ForeignKey(
        PersonnelAdmin,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='conges',
        verbose_name='Personnel admin'
    )

    type_conge = models.CharField(
        max_length=25,
        choices=TYPE_CHOIX,
        verbose_name='Type'
    )

    date_debut = models.DateField(verbose_name='Date de début')
    date_fin   = models.DateField(verbose_name='Date de fin')

    motif = models.TextField(
        blank=True,
        verbose_name='Motif / Description'
    )

    statut = models.CharField(
        max_length=15,
        choices=STATUT_CHOIX,
        default='en_attente',
        verbose_name='Statut'
    )

    approuve_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conges_approuves',
        verbose_name='Approuvé par'
    )

    document_justificatif = models.FileField(
        upload_to='conges/%Y/',
        blank=True,
        null=True,
        verbose_name='Pièce justificative'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Congé / Absence'
        verbose_name_plural = 'Congés & Absences'
        ordering            = ['-date_debut']

    def __str__(self):
        agent = self.enseignant or self.personnel_admin
        return (
            f"{agent} — {self.get_type_conge_display()} "
            f"({self.date_debut} → {self.date_fin})"
        )

    @property
    def nb_jours(self):
        """Durée du congé en jours ouvrables"""
        if self.date_debut and self.date_fin:
            delta = (self.date_fin - self.date_debut).days + 1
            return max(0, delta)
        return 0

    @property
    def agent(self):
        """Retourne l'agent concerné (enseignant ou personnel admin)"""
        return self.enseignant or self.personnel_admin
