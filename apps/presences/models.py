# ============================================================
#  apps/presences/models.py
#
#  Les 3 modèles du module présences :
#
#  ┌─────────────────────────────────────────────────────────┐
#  │  FEUILLE DE PRESENCE                                    │
#  │  (une par classe, par créneau, par date)                │
#  │                                                         │
#  │  ┌──────────────┬──────────┬────────────────────────┐   │
#  │  │ Élève        │ Statut   │ Observations           │   │
#  │  ├──────────────┼──────────┼────────────────────────┤   │
#  │  │ KABORÉ Abdou │ Présent  │                        │   │
#  │  │ OUEDRAOGO M. │ Absent   │ Sans justification     │   │
#  │  │ SAWADOGO F.  │ Retard   │ 15 min de retard       │   │
#  │  └──────────────┴──────────┴────────────────────────┘   │
#  └─────────────────────────────────────────────────────────┘
#
#  MODÈLES :
#  ─────────
#  • FeuillePresence : l'en-tête (classe + date + créneau + enseignant)
#  • LignePresence   : une ligne par élève (présent/absent/retard)
#  • Justification   : document justifiant une absence
#
#  POURQUOI DEUX MODÈLES (Feuille + Ligne) ?
#  ──────────────────────────────────────────
#  C'est le pattern "tête de facture / lignes de facture".
#  La Feuille stocke les infos communes à tous les élèves
#  (date, classe, enseignant). Chaque Ligne stocke l'info
#  spécifique à un élève (son statut de présence).
#  Ça évite de répéter la date et la classe pour chaque élève.
# ============================================================

from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


# ============================================================
#  MODÈLE FEUILLE DE PRÉSENCE
# ============================================================
#
#  Représente une session de pointage :
#  "Le lundi 15 octobre 2024, créneau 1 (7h30-9h30),
#   la Terminale D a cours de Maths avec M. Kaboré"
#
#  Table : presences_feuillpresence
#
class FeuillePresence(models.Model):

    STATUT_FEUILLE = [
        ('ouverte',   'En cours de saisie'),
        ('validee',   'Validée'),
        ('verrouilee','Verrouillée (ne peut plus être modifiée)'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    classe = models.ForeignKey(
        'eleves.Classe',
        on_delete=models.CASCADE,
        related_name='feuilles_presence',
        verbose_name='Classe'
    )

    creneau = models.ForeignKey(
        'emploi_du_temps.Creneau',
        on_delete=models.SET_NULL,
        # ↑ SET_NULL : si le créneau est supprimé de l'EDT,
        #   la feuille de présence reste (données historiques)
        null=True,
        blank=True,
        related_name='feuilles_presence',
        verbose_name='Créneau'
    )

    enseignant = models.ForeignKey(
        'personnel.Enseignant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feuilles_presence',
        verbose_name='Enseignant'
    )

    annee_scolaire = models.ForeignKey(
        'core.AnneeScolaire',
        on_delete=models.CASCADE,
        related_name='feuilles_presence',
        verbose_name='Année scolaire'
    )

    # ----------------------------------------------------------
    # INFORMATIONS DE LA SESSION
    # ----------------------------------------------------------

    date = models.DateField(
        default=timezone.now,
        verbose_name='Date du cours'
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_FEUILLE,
        default='ouverte',
        verbose_name='Statut de la feuille'
    )

    observations_generales = models.TextField(
        blank=True,
        verbose_name='Observations générales',
        help_text='Observations sur le déroulement du cours en général'
    )

    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)
    saisie_par  = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feuilles_saisies',
        verbose_name='Saisie par'
    )

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    class Meta:
        verbose_name        = 'Feuille de présence'
        verbose_name_plural = 'Feuilles de présence'
        ordering            = ['-date', 'classe']
        unique_together     = [('classe', 'creneau', 'date')]
        # ↑ Une seule feuille par (classe + créneau + date)
        #   On ne peut pas pointer deux fois la même classe
        #   au même créneau le même jour

    def __str__(self):
        return (
            f"{self.classe} — "
            f"{self.date.strftime('%d/%m/%Y')} — "
            f"{self.creneau or 'Sans créneau'}"
        )

    # ----------------------------------------------------------
    # PROPRIÉTÉS CALCULÉES
    # ----------------------------------------------------------

    @property
    def nb_presents(self):
        """Nombre d'élèves présents"""
        return self.lignes.filter(statut='present').count()

    @property
    def nb_absents(self):
        """Nombre d'élèves absents (justifiés + non justifiés)"""
        return self.lignes.filter(statut__in=['absent', 'absent_justifie']).count()

    @property
    def nb_retards(self):
        """Nombre d'élèves en retard"""
        return self.lignes.filter(statut='retard').count()

    @property
    def nb_total(self):
        """Nombre total de lignes de présence"""
        return self.lignes.count()

    @property
    def taux_presence(self):
        """Taux de présence en pourcentage (ex: 85.5)"""
        if self.nb_total == 0:
            return 0
        return round((self.nb_presents / self.nb_total) * 100, 1)

    @property
    def est_complete(self):
        """
        Vérifie si tous les élèves de la classe ont été pointés.
        Utile pour savoir si la feuille est entièrement remplie.
        """
        from apps.eleves.models import Inscription
        nb_inscrits = Inscription.objects.filter(
            classe=self.classe,
            annee_scolaire=self.annee_scolaire,
            actif=True
        ).count()
        return self.nb_total == nb_inscrits

    def generer_lignes(self):
        """
        Génère automatiquement une ligne de présence pour chaque
        élève inscrit dans la classe.

        Appelé à la création de la feuille pour pré-remplir
        toutes les lignes avec le statut 'présent' par défaut.

        Utilisation :
            feuille = FeuillePresence.objects.create(...)
            feuille.generer_lignes()
            # → crée une LignePresence pour chaque élève
        """
        from apps.eleves.models import Inscription

        inscriptions = Inscription.objects.filter(
            classe=self.classe,
            annee_scolaire=self.annee_scolaire,
            actif=True
        ).select_related('eleve').order_by('eleve__nom', 'eleve__prenom')

        lignes_a_creer = []
        for inscription in inscriptions:
            # Vérifie si la ligne existe déjà (idempotence)
            if not LignePresence.objects.filter(
                feuille=self,
                eleve=inscription.eleve
            ).exists():
                lignes_a_creer.append(
                    LignePresence(
                        feuille=self,
                        eleve=inscription.eleve,
                        statut='present',  # Présent par défaut
                    )
                )

        # bulk_create : crée toutes les lignes en UNE SEULE requête SQL
        # (beaucoup plus rapide que de faire un .save() pour chaque ligne)
        if lignes_a_creer:
            LignePresence.objects.bulk_create(lignes_a_creer)


# ============================================================
#  MODÈLE LIGNE DE PRÉSENCE
# ============================================================
#
#  Une ligne = le statut d'UN élève pour UNE feuille de présence.
#
#  Table : presences_lignepresence
#
class LignePresence(models.Model):

    STATUT_CHOIX = [
        ('present',         'Présent(e)'),
        ('absent',          'Absent(e) — Non justifié'),
        ('absent_justifie', 'Absent(e) — Justifié'),
        ('retard',          'En retard'),
        ('exclu',           'Exclu(e) du cours'),
        ('dispense',        'Dispensé(e)'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    feuille = models.ForeignKey(
        FeuillePresence,
        on_delete=models.CASCADE,
        related_name='lignes',
        # ↑ related_name='lignes' permet d'écrire :
        #   feuille.lignes.all() → toutes les lignes de cette feuille
        verbose_name='Feuille de présence'
    )

    eleve = models.ForeignKey(
        'eleves.Eleve',
        on_delete=models.CASCADE,
        related_name='lignes_presence',
        verbose_name='Élève'
    )

    # ----------------------------------------------------------
    # STATUT ET DÉTAILS
    # ----------------------------------------------------------

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='present',
        verbose_name='Statut'
    )

    minutes_retard = models.PositiveSmallIntegerField(
        default=0,
        validators=[MaxValueValidator(120)],
        # ↑ Maximum 120 minutes de retard (2h)
        verbose_name='Minutes de retard',
        help_text='Remplir seulement si statut = En retard'
    )

    observations = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Observations',
        help_text='Ex: Parti chez l\'infirmière, exclu pour comportement...'
    )

    heure_arrivee = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Heure d\'arrivée réelle',
        help_text='Remplir si l\'élève est arrivé en retard'
    )

    # ----------------------------------------------------------
    # MÉTADONNÉES
    # ----------------------------------------------------------

    class Meta:
        verbose_name        = 'Ligne de présence'
        verbose_name_plural = 'Lignes de présence'
        ordering            = ['eleve__nom', 'eleve__prenom']
        unique_together     = [('feuille', 'eleve')]
        # ↑ Un élève ne peut apparaître qu'une fois par feuille

    def __str__(self):
        return (
            f"{self.eleve.nom_complet} — "
            f"{self.get_statut_display()} — "
            f"{self.feuille.date.strftime('%d/%m/%Y')}"
        )

    # ----------------------------------------------------------
    # PROPRIÉTÉS
    # ----------------------------------------------------------

    @property
    def est_absent(self):
        return self.statut in ('absent', 'absent_justifie')

    @property
    def est_present(self):
        return self.statut == 'present'

    @property
    def est_en_retard(self):
        return self.statut == 'retard'

    @property
    def necessite_justification(self):
        """True si l'absence n'est pas encore justifiée"""
        return self.statut == 'absent'


# ============================================================
#  MODÈLE JUSTIFICATION D'ABSENCE
# ============================================================
#
#  Document fourni par le parent pour justifier une absence.
#  Ex : certificat médical, convocation administrative...
#
#  Table : presences_justification
#
class Justification(models.Model):

    TYPE_CHOIX = [
        ('medical',       'Certificat médical'),
        ('familial',      'Motif familial'),
        ('administratif', 'Convocation administrative'),
        ('sportif',       'Compétition sportive'),
        ('autre',         'Autre'),
    ]

    STATUT_CHOIX = [
        ('en_attente', 'En attente de validation'),
        ('acceptee',   'Acceptée'),
        ('refusee',    'Refusée'),
    ]

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

    ligne_presence = models.OneToOneField(
        LignePresence,
        on_delete=models.CASCADE,
        related_name='justification',
        # ↑ OneToOneField : une absence = au plus une justification
        #   On accède à la justification via : ligne.justification
        verbose_name='Ligne de présence'
    )

    # ----------------------------------------------------------
    # INFORMATIONS DE LA JUSTIFICATION
    # ----------------------------------------------------------

    type_justification = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        default='medical',
        verbose_name='Type de justification'
    )

    motif = models.TextField(
        verbose_name='Motif détaillé'
    )

    document = models.FileField(
        upload_to='justifications/%Y/%m/',
        # ↑ Les fichiers seront rangés dans :
        #   media/justifications/2024/10/certificat.pdf
        blank=True,
        null=True,
        verbose_name='Document justificatif',
        help_text='PDF ou image du certificat médical, etc.'
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='en_attente',
        verbose_name='Statut de la justification'
    )

    date_soumission = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date de soumission'
    )

    date_traitement = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Date de traitement'
    )

    traitee_par = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='justifications_traitees',
        verbose_name='Traitée par'
    )

    commentaire_admin = models.TextField(
        blank=True,
        verbose_name='Commentaire administratif',
        help_text='Remarque du censeur sur la justification'
    )

    class Meta:
        verbose_name        = 'Justification'
        verbose_name_plural = 'Justifications'
        ordering            = ['-date_soumission']

    def __str__(self):
        return (
            f"Justification de {self.ligne_presence.eleve.nom_complet} "
            f"— {self.get_type_justification_display()} "
            f"({self.get_statut_display()})"
        )

    def accepter(self, user):
        """
        Accepte la justification et met à jour le statut
        de la ligne de présence en 'absent_justifie'.

        Utilisation dans une vue :
            justification.accepter(request.user)
        """
        self.statut          = 'acceptee'
        self.traitee_par     = user
        self.date_traitement = timezone.now()
        self.save()

        # Met à jour le statut de présence de l'élève
        self.ligne_presence.statut = 'absent_justifie'
        self.ligne_presence.save()

    def refuser(self, user, commentaire=''):
        """Refuse la justification"""
        self.statut              = 'refusee'
        self.traitee_par         = user
        self.date_traitement     = timezone.now()
        self.commentaire_admin   = commentaire
        self.save()
