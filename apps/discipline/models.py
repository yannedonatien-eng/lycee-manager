# ============================================================
#  apps/discipline/models.py
#
#  Gestion de la discipline et des sanctions scolaires.
#
#  SCHÉMA :
#  Incident → Sanction → ConvocationParent
#                └──→ ConseilDiscipline (pour les cas graves)
#
#  TYPES DE SANCTIONS au Burkina Faso :
#  1. Avertissement verbal
#  2. Blâme (écrit, consigné dans le dossier)
#  3. Exclusion temporaire (1 à 8 jours)
#  4. Exclusion définitive (décidée par le Conseil)
#  5. Mise à pied (personnel)
# ============================================================

from django.db import models
from django.utils import timezone


class Incident(models.Model):
    """
    Un incident disciplinaire impliquant un ou plusieurs élèves.
    C'est le point de départ de toute procédure disciplinaire.
    """

    TYPE_CHOIX = [
        ('violence',         'Violence physique'),
        ('insulte',          'Insulte / Propos irrespectueux'),
        ('vol',              'Vol'),
        ('triche',           'Triche / Fraude à l\'examen'),
        ('absenteisme',      'Absentéisme répété'),
        ('retard_chronique', 'Retards chroniques'),
        ('vandalisme',       'Dégradation de biens'),
        ('perturbation',     'Perturbation des cours'),
        ('tenue',            'Non-respect de la tenue scolaire'),
        ('telephone',        'Usage interdit de téléphone'),
        ('drogue',           'Usage de drogue / alcool'),
        ('autre',            'Autre'),
    ]

    GRAVITE_CHOIX = [
        (1, 'Légère'),
        (2, 'Modérée'),
        (3, 'Grave'),
        (4, 'Très grave'),
    ]

    # Élève(s) concerné(s)
    eleve = models.ForeignKey(
        'eleves.Eleve', on_delete=models.CASCADE,
        related_name='incidents', verbose_name='Élève'
    )

    type_incident = models.CharField(
        max_length=25, choices=TYPE_CHOIX,
        verbose_name='Type d\'incident'
    )

    gravite = models.PositiveSmallIntegerField(
        choices=GRAVITE_CHOIX, default=1,
        verbose_name='Niveau de gravité'
    )

    date_incident = models.DateField(
        default=timezone.now, verbose_name='Date de l\'incident'
    )

    lieu = models.CharField(
        max_length=100, blank=True,
        verbose_name='Lieu', help_text='Ex: Salle A1, Couloir, Cantine...'
    )

    description = models.TextField(
        verbose_name='Description de l\'incident',
        help_text='Décrivez les faits avec précision.'
    )

    temoin = models.CharField(
        max_length=200, blank=True,
        verbose_name='Témoin(s)', help_text='Nom des témoins éventuels'
    )

    # Qui a signalé l'incident
    signale_par = models.ForeignKey(
        'core.User', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='incidents_signales',
        verbose_name='Signalé par'
    )

    # Suivi
    traite = models.BooleanField(
        default=False, verbose_name='Traité'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Incident disciplinaire'
        verbose_name_plural = 'Incidents disciplinaires'
        ordering            = ['-date_incident']

    def __str__(self):
        return (
            f"{self.eleve.nom_complet} — "
            f"{self.get_type_incident_display()} "
            f"({self.date_incident.strftime('%d/%m/%Y')})"
        )

    @property
    def nb_sanctions(self):
        return self.sanctions.count()


class Sanction(models.Model):
    """
    Sanction appliquée suite à un incident.
    """

    TYPE_CHOIX = [
        ('avertissement',   'Avertissement'),
        ('blame',           'Blâme'),
        ('retenue',         'Retenue / Travaux d\'intérêt général'),
        ('exclusion_temp',  'Exclusion temporaire'),
        ('exclusion_def',   'Exclusion définitive'),
        ('mise_a_pied',     'Mise à pied (personnel)'),
        ('convocation',     'Convocation des parents'),
    ]

    STATUT_CHOIX = [
        ('prononcee',   'Prononcée'),
        ('appliquee',   'Appliquée'),
        ('levee',       'Levée'),
        ('annulee',     'Annulée'),
    ]

    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE,
        related_name='sanctions', verbose_name='Incident'
    )

    type_sanction = models.CharField(
        max_length=20, choices=TYPE_CHOIX,
        verbose_name='Type de sanction'
    )

    date_sanction = models.DateField(
        default=timezone.now, verbose_name='Date de prononciation'
    )

    # Pour les exclusions temporaires
    date_debut_exclusion = models.DateField(
        null=True, blank=True,
        verbose_name='Début de l\'exclusion'
    )

    date_fin_exclusion = models.DateField(
        null=True, blank=True,
        verbose_name='Fin de l\'exclusion'
    )

    nb_jours_exclusion = models.PositiveSmallIntegerField(
        default=0, verbose_name='Nombre de jours d\'exclusion'
    )

    motif = models.TextField(
        verbose_name='Motif détaillé de la sanction'
    )

    statut = models.CharField(
        max_length=15, choices=STATUT_CHOIX,
        default='prononcee', verbose_name='Statut'
    )

    # Qui a prononcé la sanction
    prononcee_par = models.ForeignKey(
        'core.User', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='sanctions_prononcees',
        verbose_name='Prononcée par'
    )

    # Conditions de réintégration
    conditions_reintegration = models.TextField(
        blank=True, verbose_name='Conditions de réintégration'
    )

    # Parent informé ?
    parent_informe = models.BooleanField(
        default=False, verbose_name='Parent informé'
    )

    date_information_parent = models.DateField(
        null=True, blank=True,
        verbose_name='Date d\'information du parent'
    )

    observations = models.TextField(blank=True)
    created_at   = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Sanction'
        verbose_name_plural = 'Sanctions'
        ordering            = ['-date_sanction']

    def __str__(self):
        return (
            f"{self.get_type_sanction_display()} — "
            f"{self.incident.eleve.nom_complet} "
            f"({self.date_sanction.strftime('%d/%m/%Y')})"
        )

    @property
    def eleve(self):
        return self.incident.eleve

    @property
    def est_exclusion(self):
        return self.type_sanction in ['exclusion_temp', 'exclusion_def']


class ConvocationParent(models.Model):
    """
    Convocation formelle des parents pour un incident disciplinaire.
    Génère un document officiel imprimable.
    """

    STATUT_CHOIX = [
        ('envoyee',   'Envoyée'),
        ('confirmee', 'Confirmée par les parents'),
        ('honoree',   'Honorée (parents présents)'),
        ('ignoree',   'Ignorée (parents absents)'),
    ]

    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE,
        related_name='convocations', verbose_name='Incident'
    )

    date_convocation = models.DateField(
        verbose_name='Date de la convocation (rendez-vous)'
    )

    heure_convocation = models.TimeField(
        verbose_name='Heure'
    )

    motif = models.CharField(
        max_length=300,
        verbose_name='Objet de la convocation'
    )

    statut = models.CharField(
        max_length=15, choices=STATUT_CHOIX,
        default='envoyee', verbose_name='Statut'
    )

    compte_rendu = models.TextField(
        blank=True,
        verbose_name='Compte rendu de l\'entretien'
    )

    # SMS envoyé au parent ?
    sms_envoye = models.BooleanField(
        default=False, verbose_name='SMS envoyé'
    )

    convoquee_par = models.ForeignKey(
        'core.User', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='convocations_emises',
        verbose_name='Émise par'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Convocation des parents'
        verbose_name_plural = 'Convocations des parents'
        ordering            = ['-date_convocation']

    def __str__(self):
        return (
            f"Convocation {self.incident.eleve.nom_complet} "
            f"— {self.date_convocation.strftime('%d/%m/%Y')}"
        )


class ConseilDiscipline(models.Model):
    """
    Conseil de discipline pour les cas graves.
    Réunit la direction, des enseignants et parfois des élèves représentants.
    """

    DECISION_CHOIX = [
        ('avertissement',  'Avertissement avec sursis'),
        ('blame',          'Blâme'),
        ('exclusion_temp', 'Exclusion temporaire'),
        ('exclusion_def',  'Exclusion définitive'),
        ('acquittement',   'Acquittement'),
    ]

    incident  = models.OneToOneField(
        Incident, on_delete=models.CASCADE,
        related_name='conseil_discipline',
        verbose_name='Incident'
    )

    date_conseil = models.DateField(
        verbose_name='Date du conseil'
    )

    membres      = models.ManyToManyField(
        'core.User', blank=True,
        related_name='conseils_discipline',
        verbose_name='Membres du conseil'
    )

    decision     = models.CharField(
        max_length=20, choices=DECISION_CHOIX,
        blank=True, verbose_name='Décision du conseil'
    )

    pv           = models.TextField(
        blank=True, verbose_name='Procès-verbal'
    )

    created_at   = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Conseil de discipline'
        verbose_name_plural = 'Conseils de discipline'
        ordering            = ['-date_conseil']

    def __str__(self):
        return (
            f"Conseil — {self.incident.eleve.nom_complet} "
            f"({self.date_conseil.strftime('%d/%m/%Y')})"
        )
