# ============================================================
#  apps/core/models.py
#  Modèles de base communs à tout le projet
#
#  Un MODÈLE Django = une TABLE dans la base de données.
#  Chaque attribut de classe = une COLONNE de la table.
#
#  Django crée automatiquement un champ "id" (clé primaire)
#  dans chaque modèle, sauf si on en définit un soi-même.
# ============================================================

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


# ============================================================
#  MODÈLE USER (Utilisateur)
# ============================================================
#
#  Pourquoi hériter de AbstractUser et pas de Model ?
#  ─────────────────────────────────────────────────
#  Django a déjà un modèle User avec : username, password,
#  email, first_name, last_name, is_active, is_staff...
#
#  AbstractUser nous donne TOUT ça gratuitement.
#  On ajoute juste ce dont on a besoin en plus : le rôle,
#  le téléphone et la photo.
#
#  Table créée : core_user
#
class User(AbstractUser):

    # ----------------------------------------------------------
    # RÔLES DISPONIBLES DANS LE LYCÉE
    # ----------------------------------------------------------
    # Format : liste de tuples (valeur_en_bdd, libellé_affiché)
    # La valeur en BDD est courte pour économiser de l'espace.
    ROLES = [
        ('admin',       'Administrateur / Proviseur'),
        ('directrice',  'Directrice'),
        ('censeur',     'Censeur / DAF'),
        ('secretaire',  'Secrétaire'),
        ('enseignant',  'Enseignant'),
        ('parent',      'Parent / Tuteur'),
        ('eleve',       'Élève'),
    ]

    # ----------------------------------------------------------
    # CHAMPS SUPPLÉMENTAIRES
    # ----------------------------------------------------------

    role = models.CharField(
        max_length=20,
        choices=ROLES,
        default='eleve',
        verbose_name='Rôle',
        help_text='Détermine les droits d\'accès de l\'utilisateur'
    )
    # ↑ CharField = texte court
    # choices = liste déroulante dans l'admin
    # default = valeur par défaut à la création

    telephone = models.CharField(
        max_length=20,
        blank=True,   # Le champ peut être vide dans un formulaire
        verbose_name='Téléphone'
    )
    # ↑ blank=True signifie que le champ est OPTIONNEL

    photo = models.ImageField(
        upload_to='profils/',
        # ↑ Les photos seront stockées dans media/profils/
        blank=True,
        null=True,
        # ↑ null=True : la colonne peut être NULL en base de données
        #   blank=True : le champ peut être vide dans les formulaires
        #   On met toujours les deux ensemble pour les champs optionnels
        verbose_name='Photo de profil'
    )

    # ----------------------------------------------------------
    # MÉTADONNÉES DU MODÈLE
    # ----------------------------------------------------------
    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        # ↑ Noms affichés dans l'interface d'administration Django

    # ----------------------------------------------------------
    # REPRÉSENTATION EN CHAÎNE
    # ----------------------------------------------------------
    def __str__(self):
        # Ce qui s'affiche quand on fait str(user) ou print(user)
        # Exemple : "Koné Moussa (enseignant)"
        return f"{self.get_full_name()} ({self.get_role_display()})"
        # get_full_name() = méthode de AbstractUser → "Prénom Nom"
        # get_role_display() = méthode auto de Django → libellé du choices

    # ----------------------------------------------------------
    # PROPRIÉTÉS (raccourcis utiles dans les templates et vues)
    # ----------------------------------------------------------
    # Une @property s'utilise comme un attribut : user.is_admin
    # (pas besoin d'écrire user.is_admin())

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_directrice(self):
        return self.role == 'directrice'

    @property
    def is_secretaire(self):
        return self.role == 'secretaire'

    @property
    def is_censeur(self):
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def is_enseignant(self):
        return self.role == 'enseignant'

    @property
    def is_parent(self):
        return self.role == 'parent'

    @property
    def is_eleve_role(self):
        return self.role == 'eleve'

    # ── Permissions métier ──────────────────────────────────

    @property
    def peut_gerer_eleves(self):
        """Gérer les élèves (CRUD)"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_voir_eleves(self):
        """Voir la liste des élèves"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

    @property
    def peut_gerer_notes(self):
        """Saisir et modifier les notes"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

    @property
    def peut_gerer_presences(self):
        """Saisir les présences"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

    @property
    def peut_gerer_paie(self):
        """Accéder au module paie"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_gerer_scolarite(self):
        """Gérer les frais et paiements"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    # directrice peut VOIR la scolarite mais pas effectuer de paiement
    def peut_effectuer_paiement(self):
        return self.role in ('admin', 'censeur', 'secretaire')

    @property
    def peut_gerer_personnel(self):
        """Gérer le personnel"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_envoyer_sms(self):
        """Envoyer des SMS aux parents"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_voir_stats(self):
        """Voir le tableau de bord statistiques complet"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_gerer_examens(self):
        """Gérer les examens BEPC/BAC"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def peut_signaler_incident(self):
        """Signaler un incident disciplinaire"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

    @property
    def peut_gerer_discipline(self):
        """Gérer les sanctions (admin/censeur uniquement)"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire')

    @property
    def est_personnel(self):
        """Est membre du personnel (admin/censeur/enseignant)"""
        return self.role in ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

    @property
    def dashboard_url(self):
        """URL du tableau de bord selon le rôle"""
        if self.role in ('admin', 'directrice', 'censeur', 'secretaire'):
            return '/stats/'
        elif self.role == 'enseignant':
            return '/notes/'
        elif self.role in ('eleve', 'parent'):
            return '/eleves/mon-dossier/'
        return '/stats/'


# ============================================================
#  MODÈLE ANNEE SCOLAIRE
# ============================================================
#
#  Représente une année scolaire (ex: 2024-2025).
#  Presque toutes les données du lycée sont liées à une année :
#  les classes, les inscriptions, les notes, les bulletins de paie...
#
#  Table créée : core_anneescolaire
#
class AnneeScolaire(models.Model):

    libelle = models.CharField(
        max_length=20,
        unique=True,
        # ↑ unique=True : pas deux années avec le même libellé
        verbose_name='Libellé',
        help_text='Exemple : 2024-2025'
    )

    date_debut = models.DateField(
        verbose_name='Date de début'
    )
    # ↑ DateField = une date (sans heure) → stockée comme "YYYY-MM-DD" en BDD

    date_fin = models.DateField(
        verbose_name='Date de fin'
    )

    active = models.BooleanField(
        default=False,
        verbose_name='Année en cours',
        help_text='Une seule année peut être active à la fois'
    )
    # ↑ BooleanField = case à cocher (True/False)

    created_at = models.DateTimeField(
        auto_now_add=True,
        # ↑ auto_now_add : la date est définie automatiquement à la CRÉATION
        verbose_name='Créée le'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        # ↑ auto_now : la date est mise à jour automatiquement à chaque SAUVEGARDE
        verbose_name='Modifiée le'
    )

    class Meta:
        verbose_name = 'Année scolaire'
        verbose_name_plural = 'Années scolaires'
        ordering = ['-date_debut']
        # ↑ ordering : tri par défaut (- = décroissant → la plus récente en premier)

    def __str__(self):
        return self.libelle

    def save(self, *args, **kwargs):
        # ─────────────────────────────────────────────────────
        # On surcharge save() pour s'assurer qu'une seule année
        # est active à la fois.
        #
        # Quand on active une année :
        #   1. On désactive TOUTES les autres années
        #   2. On sauvegarde cette année-ci normalement
        # ─────────────────────────────────────────────────────
        if self.active:
            # exclude(pk=self.pk) → toutes les années SAUF celle-ci
            AnneeScolaire.objects.exclude(pk=self.pk).update(active=False)
        super().save(*args, **kwargs)
        # ↑ super().save() appelle la méthode save() originale de Model

    @classmethod
    def get_active(cls):
        """
        Retourne l'année scolaire actuellement active.
        
        Utilisation dans une vue :
            annee = AnneeScolaire.get_active()
        
        Retourne None si aucune année n'est active.
        """
        return cls.objects.filter(active=True).first()


# ============================================================
#  MODÈLE LYCEE (informations sur l'établissement)
# ============================================================
#
#  Stocke les informations générales du lycée :
#  nom, adresse, logo... utilisés dans les en-têtes des bulletins.
#
#  Table créée : core_lycee
#
class Lycee(models.Model):

    nom = models.CharField(
        max_length=200,
        verbose_name='Nom du lycée'
    )

    acronyme = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Acronyme',
        help_text='Ex: LMSK'
    )

    adresse = models.TextField(
        blank=True,
        verbose_name='Adresse complète'
    )
    # ↑ TextField = texte long (plusieurs lignes, pas de limite)

    telephone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Téléphone'
    )

    email = models.EmailField(
        blank=True,
        verbose_name='Email officiel'
    )
    # ↑ EmailField = texte validé comme une adresse email

    logo = models.ImageField(
        upload_to='lycee/',
        blank=True,
        null=True,
        verbose_name='Logo'
    )

    devise = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Devise du lycée'
    )

    ministere = models.CharField(
        max_length=200,
        blank=True,
        default='Ministère de l\'Éducation Nationale',
        verbose_name='Ministère de tutelle'
    )

    class Meta:
        verbose_name = 'Lycée'
        verbose_name_plural = 'Lycées'

    def __str__(self):
        return self.nom

    @classmethod
    def get_current(cls):
        """Retourne les informations du lycée (il n'y en a qu'un)"""
        return cls.objects.first()
