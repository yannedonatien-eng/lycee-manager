# ============================================================
#  apps/examens/models.py
#
#  Gestion des examens officiels burkinabè :
#  • BEPC (Brevet d'Études du Premier Cycle) → Classe de 3ème
#  • BAC  (Baccalauréat)                     → Classe de Terminale
#
#  SCHÉMA :
#  Session (BEPC 2025)
#    ├── Candidat (élève inscrit à l'examen)
#    ├── SalleExamen (salle + capacité + surveillants)
#    ├── AffectationSalle (quel candidat dans quelle salle)
#    └── ResultatExamen (résultat final officiel)
# ============================================================

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class SessionExamen(models.Model):
    """
    Une session d'examen officiel.
    Ex : "BEPC Session 2025", "BAC Série D Session 2025"
    """

    TYPE_CHOIX = [
        ('bepc', 'BEPC — Brevet d\'Études du Premier Cycle'),
        ('bac',  'BAC — Baccalauréat'),
        ('cap',  'CAP — Certificat d\'Aptitude Professionnelle'),
    ]

    SERIE_CHOIX = [
        ('A',    'Série A  — Lettres et Sciences Humaines'),
        ('B',    'Série B  — Sciences Économiques et Sociales'),
        ('C',    'Série C  — Mathématiques et Sciences Physiques'),
        ('D',    'Série D  — Sciences de la Vie et de la Terre'),
        ('E',    'Série E  — Mathématiques et Techniques'),
        ('F1',   'Série F1 — Génie Mécanique'),
        ('F3',   'Série F3 — Génie Électrotechnique'),
        ('G2',   'Série G2 — Techniques Quantitatives de Gestion'),
        ('NONE', 'Sans série (BEPC)'),
    ]

    STATUT_CHOIX = [
        ('preparation', 'En préparation'),
        ('inscriptions','Inscriptions ouvertes'),
        ('en_cours',    'En cours'),
        ('deliberation','En délibération'),
        ('resultats',   'Résultats publiés'),
        ('archive',     'Archivée'),
    ]

    type_examen    = models.CharField(max_length=10, choices=TYPE_CHOIX, verbose_name='Type d\'examen')
    serie          = models.CharField(max_length=5, choices=SERIE_CHOIX, default='NONE', verbose_name='Série')
    annee          = models.PositiveSmallIntegerField(verbose_name='Année de la session')
    annee_scolaire = models.ForeignKey('core.AnneeScolaire', on_delete=models.PROTECT, related_name='sessions_examen', verbose_name='Année scolaire')
    libelle        = models.CharField(max_length=200, verbose_name='Libellé', help_text='Ex: BEPC Session 2025')
    date_debut     = models.DateField(null=True, blank=True, verbose_name='Date de début des épreuves')
    date_fin       = models.DateField(null=True, blank=True, verbose_name='Date de fin')
    statut         = models.CharField(max_length=15, choices=STATUT_CHOIX, default='preparation', verbose_name='Statut')
    centre_examen  = models.CharField(max_length=200, blank=True, verbose_name='Centre d\'examen', help_text='Ex: Lycée Philippe Zinda Kaboré')
    observations   = models.TextField(blank=True)
    created_at     = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Session d\'examen'
        verbose_name_plural = 'Sessions d\'examens'
        ordering            = ['-annee', 'type_examen']
        unique_together     = [('type_examen', 'serie', 'annee')]

    def __str__(self):
        if self.serie and self.serie != 'NONE':
            return f"{self.get_type_examen_display()} Série {self.serie} — {self.annee}"
        return f"{self.get_type_examen_display()} — {self.annee}"

    @property
    def nb_candidats(self):
        return self.candidats.count()

    @property
    def nb_admis(self):
        return self.candidats.filter(resultat='admis').count()

    @property
    def taux_reussite(self):
        total = self.nb_candidats
        if not total:
            return 0
        return round(self.nb_admis / total * 100, 1)


class CandidatExamen(models.Model):
    """
    Un élève inscrit à une session d'examen.
    """

    STATUT_INSCRIPTION = [
        ('inscrit',    'Inscrit'),
        ('confirme',   'Dossier confirmé'),
        ('convoque',   'Convoqué'),
        ('absent',     'Absent le jour J'),
        ('exclu',      'Exclu'),
    ]

    RESULTAT_CHOIX = [
        ('en_attente', 'En attente'),
        ('admis',      'Admis'),
        ('ajourné',    'Ajourné'),
        ('admis_rattrapage', 'Admis au rattrapage'),
        ('exclu',      'Exclu'),
    ]

    session = models.ForeignKey(
        SessionExamen, on_delete=models.CASCADE,
        related_name='candidats', verbose_name='Session'
    )
    eleve = models.ForeignKey(
        'eleves.Eleve', on_delete=models.PROTECT,
        related_name='candidatures_examen', verbose_name='Élève'
    )

    # Numéro de table (tiré au sort ou attribué)
    numero_table = models.CharField(
        max_length=20, blank=True, verbose_name='Numéro de table',
        help_text='Ex: BF2025-0001'
    )

    statut_inscription = models.CharField(
        max_length=15, choices=STATUT_INSCRIPTION,
        default='inscrit', verbose_name='Statut inscription'
    )

    # Résultat final
    resultat = models.CharField(
        max_length=20, choices=RESULTAT_CHOIX,
        default='en_attente', verbose_name='Résultat'
    )

    moyenne_examen = models.DecimalField(
        max_digits=5, decimal_places=2,
        null=True, blank=True,
        validators=[MinValueValidator(Decimal('0')), MaxValueValidator(Decimal('20'))],
        verbose_name='Moyenne à l\'examen'
    )

    mention = models.CharField(
        max_length=20, blank=True, verbose_name='Mention',
        help_text='Passable, Assez Bien, Bien, Très Bien'
    )

    # Informations sur les épreuves
    note_francais    = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note Français')
    note_maths       = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note Maths')
    note_svt         = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note SVT')
    note_philo       = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note Philo')
    note_hg          = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note HG')
    note_anglais     = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note Anglais')
    note_pc          = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, verbose_name='Note PC')

    observations = models.CharField(max_length=200, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Candidat à l\'examen'
        verbose_name_plural = 'Candidats aux examens'
        unique_together     = [('session', 'eleve')]
        ordering            = ['numero_table', 'eleve__nom']

    def __str__(self):
        return f"{self.eleve.nom_complet} — {self.session} (Table {self.numero_table or '?'})"

    def save(self, *args, **kwargs):
        # Génère le numéro de table si vide
        if not self.numero_table and self.session_id:
            count = CandidatExamen.objects.filter(
                session=self.session
            ).count()
            annee = self.session.annee
            self.numero_table = f"BF{annee}-{str(count + 1).zfill(4)}"
        super().save(*args, **kwargs)


class SalleExamen(models.Model):
    """Salle utilisée pour un examen avec ses surveillants"""

    session        = models.ForeignKey(SessionExamen, on_delete=models.CASCADE, related_name='salles_examen', verbose_name='Session')
    salle          = models.ForeignKey('emploi_du_temps.Salle', on_delete=models.PROTECT, related_name='salles_examen', verbose_name='Salle')
    capacite_exam  = models.PositiveSmallIntegerField(verbose_name='Capacité pour l\'examen')
    surveillants   = models.ManyToManyField('personnel.Enseignant', blank=True, related_name='surveillances', verbose_name='Surveillants')

    class Meta:
        verbose_name        = 'Salle d\'examen'
        verbose_name_plural = 'Salles d\'examen'
        unique_together     = [('session', 'salle')]

    def __str__(self):
        return f"{self.salle.nom} — {self.session} ({self.capacite_exam} places)"


class AffectationSalle(models.Model):
    """Affectation d'un candidat à une salle"""

    candidat = models.OneToOneField(CandidatExamen, on_delete=models.CASCADE, related_name='affectation', verbose_name='Candidat')
    salle    = models.ForeignKey(SalleExamen, on_delete=models.CASCADE, related_name='candidats_salle', verbose_name='Salle')
    place    = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Numéro de place')

    class Meta:
        verbose_name        = 'Affectation de salle'
        verbose_name_plural = 'Affectations de salles'

    def __str__(self):
        return f"{self.candidat.eleve.nom_complet} → {self.salle.salle.nom} place {self.place}"
