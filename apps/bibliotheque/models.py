# ============================================================
#  apps/bibliotheque/models.py
#
#  SCHÉMA :
#  Ouvrage → Exemplaire → Pret (emprunts élèves / enseignants)
#  Document (ressources pédagogiques numériques)
# ============================================================

from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator


class CategorieOuvrage(models.Model):
    nom         = models.CharField(max_length=100, unique=True, verbose_name='Catégorie')
    description = models.TextField(blank=True)

    class Meta:
        verbose_name        = 'Catégorie d\'ouvrage'
        verbose_name_plural = 'Catégories d\'ouvrages'
        ordering            = ['nom']

    def __str__(self):
        return self.nom


class Ouvrage(models.Model):
    """Représente un titre (le livre en tant que concept)"""

    TYPE_CHOIX = [
        ('livre',       'Livre'),
        ('manuel',      'Manuel scolaire'),
        ('revue',       'Revue / Magazine'),
        ('dictionnaire','Dictionnaire'),
        ('atlas',       'Atlas'),
        ('autre',       'Autre'),
    ]

    titre        = models.CharField(max_length=300, verbose_name='Titre')
    auteur       = models.CharField(max_length=200, blank=True, verbose_name='Auteur(s)')
    editeur      = models.CharField(max_length=100, blank=True, verbose_name='Éditeur')
    isbn         = models.CharField(max_length=20,  blank=True, unique=True, null=True, verbose_name='ISBN')
    annee_edition = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name='Année d\'édition')
    type_ouvrage = models.CharField(max_length=20, choices=TYPE_CHOIX, default='livre', verbose_name='Type')
    categorie    = models.ForeignKey(CategorieOuvrage, on_delete=models.SET_NULL, null=True, blank=True, related_name='ouvrages', verbose_name='Catégorie')
    description  = models.TextField(blank=True, verbose_name='Description / Résumé')
    couverture   = models.ImageField(upload_to='bibliotheque/couvertures/', blank=True, null=True, verbose_name='Image de couverture')
    nb_exemplaires = models.PositiveSmallIntegerField(default=1, verbose_name='Nombre d\'exemplaires')
    created_at   = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Ouvrage'
        verbose_name_plural = 'Ouvrages'
        ordering            = ['titre']

    def __str__(self):
        return f"{self.titre} ({self.auteur})" if self.auteur else self.titre

    @property
    def nb_disponibles(self):
        """Nombre d'exemplaires disponibles (non empruntés)"""
        en_pret = Pret.objects.filter(
            ouvrage=self,
            statut='en_cours'
        ).count()
        return max(0, self.nb_exemplaires - en_pret)

    @property
    def est_disponible(self):
        return self.nb_disponibles > 0


class Pret(models.Model):
    """Emprunt d'un ouvrage par un élève ou un enseignant"""

    STATUT_CHOIX = [
        ('en_cours', 'En cours'),
        ('rendu',    'Rendu'),
        ('en_retard','En retard'),
        ('perdu',    'Perdu'),
    ]

    ouvrage = models.ForeignKey(
        Ouvrage, on_delete=models.PROTECT,
        related_name='prets', verbose_name='Ouvrage'
    )

    # L'emprunteur peut être un élève OU un enseignant
    eleve = models.ForeignKey(
        'eleves.Eleve', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='prets', verbose_name='Élève'
    )
    enseignant = models.ForeignKey(
        'personnel.Enseignant', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='prets', verbose_name='Enseignant'
    )

    date_pret    = models.DateField(default=timezone.now, verbose_name='Date d\'emprunt')
    date_retour_prevue = models.DateField(verbose_name='Date de retour prévue')
    date_retour_effective = models.DateField(null=True, blank=True, verbose_name='Date de retour effective')
    statut       = models.CharField(max_length=10, choices=STATUT_CHOIX, default='en_cours', verbose_name='Statut')
    observations = models.CharField(max_length=200, blank=True, verbose_name='Observations')
    gere_par     = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='prets_geres', verbose_name='Géré par')
    created_at   = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Prêt'
        verbose_name_plural = 'Prêts'
        ordering            = ['-date_pret']

    def __str__(self):
        emprunteur = self.eleve or self.enseignant
        return f"{self.ouvrage.titre} → {emprunteur} ({self.date_pret})"

    @property
    def emprunteur(self):
        return self.eleve or self.enseignant

    @property
    def est_en_retard(self):
        if self.statut != 'en_cours':
            return False
        return timezone.now().date() > self.date_retour_prevue

    @property
    def jours_retard(self):
        if not self.est_en_retard:
            return 0
        return (timezone.now().date() - self.date_retour_prevue).days

    def rendre(self):
        """Enregistre le retour de l'ouvrage"""
        self.statut                = 'rendu'
        self.date_retour_effective = timezone.now().date()
        self.save()


class Document(models.Model):
    """Ressources pédagogiques numériques partagées"""

    TYPE_CHOIX = [
        ('cours',     'Cours'),
        ('exercice',  'Exercice / TD'),
        ('examen',    'Sujet d\'examen'),
        ('correction','Correction'),
        ('autre',     'Autre'),
    ]

    titre       = models.CharField(max_length=200, verbose_name='Titre')
    description = models.TextField(blank=True, verbose_name='Description')
    type_doc    = models.CharField(max_length=15, choices=TYPE_CHOIX, default='cours', verbose_name='Type')
    matiere     = models.ForeignKey('emploi_du_temps.Matiere', on_delete=models.SET_NULL, null=True, blank=True, related_name='documents', verbose_name='Matière')
    niveau      = models.ForeignKey('eleves.Niveau', on_delete=models.SET_NULL, null=True, blank=True, related_name='documents', verbose_name='Niveau')
    fichier     = models.FileField(upload_to='bibliotheque/documents/%Y/', verbose_name='Fichier')
    auteur      = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='documents', verbose_name='Déposé par')
    created_at  = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Document pédagogique'
        verbose_name_plural = 'Documents pédagogiques'
        ordering            = ['-created_at']

    def __str__(self):
        return f"{self.titre} ({self.get_type_doc_display()})"
