# ============================================================
#  apps/eleves/models.py
#  Les 5 modèles de l'app élèves :
#
#  Niveau → Classe → Inscription ← Eleve ← Tuteur
#
#  Comment lire ce schéma ?
#  ─────────────────────────
#  • Un Niveau (ex: "Terminale") contient plusieurs Classe
#  • Une Classe (ex: "Terminale D") accueille plusieurs Eleve via Inscription
#  • Un Eleve a un ou plusieurs Tuteur (père, mère, tuteur légal...)
#  • Une Inscription relie un Eleve + une Classe + une AnneeScolaire
#
#  En base de données, chaque modèle = une table.
#  Les relations entre modèles = des clés étrangères (ForeignKey).
# ============================================================

from django.db import models
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.urls import reverse
from django.utils import timezone

# On importe les modèles dont on a besoin depuis d'autres apps
from apps.core.models import AnneeScolaire


# ============================================================
#  MODÈLE NIVEAU
# ============================================================
#
#  Représente un niveau scolaire : 6ème, 5ème, 4ème, 3ème,
#  2nde, 1ère, Terminale.
#
#  C'est le modèle le plus simple — juste un nom et un ordre.
#  Table créée en BDD : eleves_niveau
#
class Niveau(models.Model):

    # ----------------------------------------------------------
    # CONSTANTES DE CLASSE
    # ----------------------------------------------------------
    # On définit les choix possibles comme des constantes.
    # Bonne pratique : les valeurs en BDD sont courtes (ex: 'TLE')
    # et les libellés affichés sont lisibles (ex: 'Terminale').
    NOMS_CHOIX = [
        ('6EME', '6ème'),
        ('5EME', '5ème'),
        ('4EME', '4ème'),
        ('3EME', '3ème'),
        ('2NDE', '2nde'),
        ('1ERE', '1ère'),
        ('TLE',  'Terminale'),
    ]

    # ----------------------------------------------------------
    # CHAMPS
    # ----------------------------------------------------------

    nom = models.CharField(
        max_length=10,
        choices=NOMS_CHOIX,
        unique=True,
        # ↑ unique=True : on ne peut pas avoir deux fois "Terminale"
        verbose_name='Niveau'
    )

    ordre = models.PositiveSmallIntegerField(
        # ↑ PositiveSmallIntegerField : entier positif petit (0 à 32767)
        #   Idéal pour un numéro d'ordre
        default=0,
        verbose_name='Ordre d\'affichage',
        help_text='1 pour 6ème, 7 pour Terminale (tri croissant)'
    )

    class Meta:
        verbose_name = 'Niveau'
        verbose_name_plural = 'Niveaux'
        ordering = ['ordre']
        # ↑ Par défaut, les niveaux seront triés par ordre croissant

    def __str__(self):
        # get_nom_display() retourne le libellé lisible ('Terminale')
        # au lieu de la valeur stockée ('TLE')
        return self.get_nom_display()


# ============================================================
#  MODÈLE CLASSE
# ============================================================
#
#  Représente une classe concrète : "Terminale D", "3ème A", etc.
#  Une classe appartient à un Niveau et a un enseignant principal.
#
#  Table créée en BDD : eleves_classe
#
class Classe(models.Model):

    # ----------------------------------------------------------
    # SÉRIE (filières du lycée burkinabè)
    # ----------------------------------------------------------
    SERIES_CHOIX = [
        ('A',   'Série A (Lettres et Sciences Humaines)'),
        ('B',   'Série B (Économie et Sciences Sociales)'),
        ('C',   'Série C (Mathématiques et Sciences Physiques)'),
        ('D',   'Série D (Sciences de la Vie et de la Terre)'),
        ('F',   'Série F (Sciences et Techniques Industrielles)'),
        ('G',   'Série G (Sciences et Techniques de Gestion)'),
        ('NONE','Sans série (6ème, 5ème, 4ème, 3ème)'),
    ]

    # ----------------------------------------------------------
    # CHAMPS
    # ----------------------------------------------------------

    niveau = models.ForeignKey(
        # ↑ ForeignKey = clé étrangère = relation "plusieurs-à-un"
        #   Plusieurs Classe peuvent appartenir au même Niveau
        Niveau,
        on_delete=models.PROTECT,
        # ↑ on_delete=PROTECT : si on essaie de supprimer un Niveau
        #   qui a des classes, Django bloque et affiche une erreur.
        #   (Alternative : CASCADE supprime aussi les classes liées)
        related_name='classes',
        # ↑ related_name : permet d'accéder aux classes d'un niveau
        #   depuis le niveau lui-même : niveau.classes.all()
        verbose_name='Niveau'
    )

    lettre = models.CharField(
        max_length=1,
        verbose_name='Lettre',
        help_text='Ex: A, B, C, D...'
    )
    # ↑ La lettre identifie la classe : "Terminale D" → lettre = "D"

    serie = models.CharField(
        max_length=10,
        choices=SERIES_CHOIX,
        default='NONE',
        verbose_name='Série / Filière'
    )

    effectif_max = models.PositiveSmallIntegerField(
        default=60,
        validators=[
            MinValueValidator(1),   # Au moins 1 élève
            MaxValueValidator(100), # Maximum 100 élèves
        ],
        verbose_name='Effectif maximum'
    )

    # Enseignant principal (professeur principal) de la classe
    # null=True car la classe peut exister sans professeur principal assigné
    professeur_principal = models.ForeignKey(
        'personnel.Enseignant',
        # ↑ On référence un modèle d'une autre app avec une chaîne
        #   'nom_app.NomModele' pour éviter les imports circulaires
        on_delete=models.SET_NULL,
        # ↑ SET_NULL : si le prof est supprimé, ce champ devient NULL
        #   (la classe reste, juste sans prof principal)
        null=True,
        blank=True,
        related_name='classe_principale',
        verbose_name='Professeur principal'
    )

    annee_scolaire = models.ForeignKey(
        AnneeScolaire,
        on_delete=models.PROTECT,
        related_name='classes',
        verbose_name='Année scolaire'
    )

    class Meta:
        verbose_name = 'Classe'
        verbose_name_plural = 'Classes'
        ordering = ['niveau__ordre', 'lettre']
        # ↑ Tri par niveau d'abord (via __), puis par lettre
        unique_together = [('niveau', 'lettre', 'annee_scolaire')]
        # ↑ unique_together : la combinaison (niveau + lettre + année)
        #   doit être unique. On ne peut pas avoir deux "Terminale D 2024-2025"

    def __str__(self):
        # Exemple : "Terminale D (2024-2025)"
        return f"{self.niveau} {self.lettre} ({self.annee_scolaire})"

    @property
    def nom_complet(self):
        """Retourne 'Terminale D' sans l'année"""
        return f"{self.niveau} {self.lettre}"

    @property
    def effectif_actuel(self):
        """Retourne le nombre d'élèves inscrits dans cette classe"""
        # .inscriptions est le related_name défini dans Inscription
        return self.inscriptions.filter(actif=True).count()

    @property
    def places_restantes(self):
        """Retourne le nombre de places encore disponibles"""
        return self.effectif_max - self.effectif_actuel

    def get_absolute_url(self):
        """URL vers la page de détail de cette classe"""
        return reverse('eleves:classe_detail', kwargs={'pk': self.pk})


# ============================================================
#  MODÈLE TUTEUR
# ============================================================
#
#  Représente un parent ou tuteur légal d'un élève.
#  Un tuteur peut avoir plusieurs enfants dans le lycée.
#
#  Table créée en BDD : eleves_tuteur
#
class Tuteur(models.Model):

    LIEN_CHOIX = [
        ('pere',         'Père'),
        ('mere',         'Mère'),
        ('tuteur',       'Tuteur légal'),
        ('grand_parent', 'Grand-parent'),
        ('oncle_tante',  'Oncle / Tante'),
        ('autre',        'Autre'),
    ]

    # ----------------------------------------------------------
    # CHAMPS IDENTITÉ
    # ----------------------------------------------------------

    nom = models.CharField(
        max_length=100,
        verbose_name='Nom de famille'
    )

    prenom = models.CharField(
        max_length=100,
        verbose_name='Prénom(s)'
    )

    lien_parente = models.CharField(
        max_length=20,
        choices=LIEN_CHOIX,
        default='pere',
        verbose_name='Lien de parenté'
    )

    # ----------------------------------------------------------
    # CHAMPS CONTACT
    # ----------------------------------------------------------

    # Validateur de numéro de téléphone burkinabè
    # Les numéros au Burkina Faso font 8 chiffres (ex: 70123456)
    telephone_validator = RegexValidator(
        regex=r'^\+?[\d\s\-]{8,15}$',
        message='Entrez un numéro de téléphone valide (8 à 15 chiffres)'
    )

    telephone = models.CharField(
        max_length=20,
        validators=[telephone_validator],
        verbose_name='Téléphone principal'
    )

    telephone2 = models.CharField(
        max_length=20,
        blank=True,
        validators=[telephone_validator],
        verbose_name='Téléphone secondaire'
    )

    email = models.EmailField(
        blank=True,
        verbose_name='Email'
    )

    adresse = models.TextField(
        blank=True,
        verbose_name='Adresse'
    )

    profession = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Profession'
    )

    # ----------------------------------------------------------
    # LIEN AVEC LE COMPTE UTILISATEUR (optionnel)
    # ----------------------------------------------------------
    # Si le tuteur veut accéder au portail parents,
    # on lui crée un compte User lié ici.
    user = models.OneToOneField(
        'core.User',
        # ↑ OneToOneField : un tuteur = un seul compte User, et vice versa
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tuteur_profil',
        verbose_name='Compte utilisateur'
    )

    class Meta:
        verbose_name = 'Tuteur'
        verbose_name_plural = 'Tuteurs'
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"{self.nom} {self.prenom} ({self.get_lien_parente_display()})"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"


# ============================================================
#  MODÈLE ELEVE
# ============================================================
#
#  Le dossier complet d'un élève.
#  C'est le modèle central de toute l'application.
#
#  Table créée en BDD : eleves_eleve
#
class Eleve(models.Model):

    SEXE_CHOIX = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ]

    STATUT_CHOIX = [
        ('actif',      'Actif'),
        ('transfere',  'Transféré'),
        ('exclu',      'Exclu'),
        ('diplome',    'Diplômé'),
        ('abandonne',  'A abandonné'),
    ]

    # ----------------------------------------------------------
    # IDENTIFIANT UNIQUE
    # ----------------------------------------------------------

    matricule = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Matricule',
        help_text='Identifiant unique de l\'élève (ex: EL-2024-0001)'
    )
    # ↑ Le matricule est généré automatiquement dans la méthode save()

    # ----------------------------------------------------------
    # IDENTITÉ
    # ----------------------------------------------------------

    nom = models.CharField(
        max_length=100,
        verbose_name='Nom de famille'
    )

    prenom = models.CharField(
        max_length=150,
        verbose_name='Prénom(s)'
    )

    sexe = models.CharField(
        max_length=1,
        choices=SEXE_CHOIX,
        verbose_name='Sexe'
    )

    date_naissance = models.DateField(
        verbose_name='Date de naissance'
    )

    lieu_naissance = models.CharField(
        max_length=100,
        verbose_name='Lieu de naissance'
    )

    nationalite = models.CharField(
        max_length=50,
        default='Burkinabè',
        verbose_name='Nationalité'
    )

    photo = models.ImageField(
        upload_to='eleves/photos/',
        # ↑ Les photos seront stockées dans : media/eleves/photos/
        blank=True,
        null=True,
        verbose_name='Photo'
    )

    # ----------------------------------------------------------
    # RELATIONS FAMILIALES
    # ----------------------------------------------------------

    tuteurs = models.ManyToManyField(
        Tuteur,
        # ↑ ManyToManyField : un élève peut avoir PLUSIEURS tuteurs,
        #   et un tuteur peut avoir PLUSIEURS élèves.
        #   Django crée automatiquement une table de liaison :
        #   eleves_eleve_tuteurs (id, eleve_id, tuteur_id)
        through='LienFamilial',
        # ↑ through : on utilise une table intermédiaire personnalisée
        #   pour pouvoir ajouter des champs (ex: tuteur principal)
        related_name='eleves',
        verbose_name='Tuteurs'
    )

    # ----------------------------------------------------------
    # INFORMATIONS SCOLAIRES
    # ----------------------------------------------------------

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='actif',
        verbose_name='Statut'
    )

    date_inscription = models.DateField(
        default=timezone.now,
        verbose_name='Date d\'inscription'
    )

    # Redoublant = a déjà été dans ce niveau l'année précédente
    est_redoublant = models.BooleanField(
        default=False,
        verbose_name='Redoublant'
    )

    # ----------------------------------------------------------
    # INFORMATIONS MÉDICALES (optionnel)
    # ----------------------------------------------------------

    groupe_sanguin = models.CharField(
        max_length=5,
        blank=True,
        verbose_name='Groupe sanguin',
        help_text='Ex: A+, O-, AB+'
    )

    allergies = models.TextField(
        blank=True,
        verbose_name='Allergies / informations médicales'
    )

    # ----------------------------------------------------------
    # LIEN AVEC LE COMPTE UTILISATEUR (portail élève)
    # ----------------------------------------------------------

    user = models.OneToOneField(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='eleve_profil',
        verbose_name='Compte utilisateur'
    )

    # ----------------------------------------------------------
    # TIMESTAMPS (dates automatiques)
    # ----------------------------------------------------------

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    class Meta:
        verbose_name = 'Élève'
        verbose_name_plural = 'Élèves'
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"{self.nom} {self.prenom} ({self.matricule})"

    # ----------------------------------------------------------
    # MÉTHODES
    # ----------------------------------------------------------

    def save(self, *args, **kwargs):
        """
        Génère automatiquement le matricule si l'élève est nouveau.

        Comment ça marche ?
        ─────────────────
        • Si self.pk est None → l'élève n'est pas encore en BDD (c'est une création)
        • On compte les élèves existants et on numérote à partir de là
        • Format : EL-2024-0001, EL-2024-0002, etc.
        """
        if not self.pk and not self.matricule:
            annee = timezone.now().year
            # Compte les élèves déjà créés cette année
            count = Eleve.objects.filter(
                matricule__startswith=f'EL-{annee}-'
            ).count()
            # Crée le matricule formaté avec zfill (ex: 1 → "0001")
            self.matricule = f'EL-{annee}-{str(count + 1).zfill(4)}'
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        """URL vers la fiche de l'élève"""
        return reverse('eleves:detail', kwargs={'pk': self.pk})

    @property
    def nom_complet(self):
        """Retourne 'Prénom Nom' de l'élève"""
        return f"{self.prenom} {self.nom}"

    @property
    def age(self):
        """Calcule l'âge actuel de l'élève"""
        today = timezone.now().date()
        born = self.date_naissance
        # Calcul précis en tenant compte des anniversaires
        return today.year - born.year - (
            (today.month, today.day) < (born.month, born.day)
        )

    @property
    def classe_actuelle(self):
        """
        Retourne la classe de l'élève pour l'année scolaire active.
        Retourne None si l'élève n'est pas inscrit cette année.
        """
        annee_active = AnneeScolaire.get_active()
        if not annee_active:
            return None
        inscription = self.inscriptions.filter(
            annee_scolaire=annee_active,
            actif=True
        ).first()
        # .first() retourne None si aucune inscription trouvée
        return inscription.classe if inscription else None

    @property
    def tuteur_principal(self):
        """Retourne le tuteur principal de l'élève"""
        lien = self.liens_familiaux.filter(est_principal=True).first()
        return lien.tuteur if lien else None


# ============================================================
#  MODÈLE LIEN FAMILIAL (table intermédiaire)
# ============================================================
#
#  Table intermédiaire entre Eleve et Tuteur.
#  Permet d'ajouter des champs sur la relation :
#  - est_principal : ce tuteur est-il le contact principal ?
#  - peut_recuperer : ce tuteur est-il autorisé à récupérer l'enfant ?
#
#  Table créée en BDD : eleves_lienfamilial
#
class LienFamilial(models.Model):

    eleve = models.ForeignKey(
        Eleve,
        on_delete=models.CASCADE,
        # ↑ CASCADE : si l'élève est supprimé, ses liens familiaux
        #   sont automatiquement supprimés aussi
        related_name='liens_familiaux',
        verbose_name='Élève'
    )

    tuteur = models.ForeignKey(
        Tuteur,
        on_delete=models.CASCADE,
        related_name='liens_familiaux',
        verbose_name='Tuteur'
    )

    est_principal = models.BooleanField(
        default=False,
        verbose_name='Contact principal',
        help_text='Ce tuteur sera contacté en priorité'
    )

    peut_recuperer = models.BooleanField(
        default=True,
        verbose_name='Peut récupérer l\'enfant',
        help_text='Autorisé à récupérer l\'enfant à l\'école'
    )

    class Meta:
        verbose_name = 'Lien familial'
        verbose_name_plural = 'Liens familiaux'
        unique_together = [('eleve', 'tuteur')]
        # ↑ Un même tuteur ne peut pas être lié deux fois au même élève

    def __str__(self):
        return f"{self.tuteur} → {self.eleve.nom_complet}"


# ============================================================
#  MODÈLE INSCRIPTION
# ============================================================
#
#  Relie un élève à une classe pour une année scolaire donnée.
#  C'est cette table qui dit : "Cet élève est en Terminale D
#  pour l'année scolaire 2024-2025".
#
#  Pourquoi une table séparée et pas juste un ForeignKey
#  Classe dans Eleve ?
#  ────────────────────────────────────────────────────────
#  Parce qu'un élève change de classe chaque année !
#  Avec une table Inscription, on garde l'historique complet :
#  • 2022-2023 : 3ème A
#  • 2023-2024 : 2nde C
#  • 2024-2025 : 1ère C
#
#  Table créée en BDD : eleves_inscription
#
class Inscription(models.Model):

    RESULTAT_CHOIX = [
        ('en_cours', 'En cours'),
        ('admis',    'Admis(e)'),
        ('redouble', 'Redouble'),
        ('transfere','Transféré(e)'),
        ('exclu',    'Exclu(e)'),
        ('abandonne','A abandonné'),
    ]

    # ----------------------------------------------------------
    # RELATIONS PRINCIPALES
    # ----------------------------------------------------------

    eleve = models.ForeignKey(
        Eleve,
        on_delete=models.CASCADE,
        related_name='inscriptions',
        # ↑ related_name='inscriptions' permet d'écrire :
        #   eleve.inscriptions.all() → toutes les inscriptions de l'élève
        verbose_name='Élève'
    )

    classe = models.ForeignKey(
        Classe,
        on_delete=models.PROTECT,
        related_name='inscriptions',
        verbose_name='Classe'
    )

    annee_scolaire = models.ForeignKey(
        AnneeScolaire,
        on_delete=models.PROTECT,
        related_name='inscriptions',
        verbose_name='Année scolaire'
    )

    # ----------------------------------------------------------
    # INFORMATIONS D'INSCRIPTION
    # ----------------------------------------------------------

    date_inscription = models.DateField(
        default=timezone.now,
        verbose_name='Date d\'inscription'
    )

    numero_place = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='Numéro de place',
        help_text='Place de l\'élève dans la salle de classe'
    )

    actif = models.BooleanField(
        default=True,
        verbose_name='Inscription active',
        help_text='Décocher si l\'élève a quitté la classe en cours d\'année'
    )

    # ----------------------------------------------------------
    # RÉSULTAT EN FIN D'ANNÉE
    # ----------------------------------------------------------

    resultat = models.CharField(
        max_length=20,
        choices=RESULTAT_CHOIX,
        default='en_cours',
        verbose_name='Résultat de fin d\'année'
    )

    observations = models.TextField(
        blank=True,
        verbose_name='Observations'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    class Meta:
        verbose_name = 'Inscription'
        verbose_name_plural = 'Inscriptions'
        ordering = ['-annee_scolaire__date_debut', 'eleve__nom']
        unique_together = [('eleve', 'annee_scolaire')]
        # ↑ Un élève ne peut être inscrit qu'UNE FOIS par année scolaire
        #   (dans une seule classe à la fois)

    def __str__(self):
        return (
            f"{self.eleve.nom_complet} → "
            f"{self.classe} ({self.annee_scolaire})"
        )
