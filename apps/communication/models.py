# ============================================================
#  apps/communication/models.py
#
#  SCHÉMA :
#
#  Annonce  → visible par tous (tableau d'affichage numérique)
#  Message  → messagerie interne entre utilisateurs
#  Notification → alerte système (absence, note, paiement...)
#
# ============================================================

from django.db import models
from django.utils import timezone


# ============================================================
#  MODÈLE ANNONCE
# ============================================================
class Annonce(models.Model):

    CATEGORIE_CHOIX = [
        ('generale',     'Annonce générale'),
        ('pedagogique',  'Information pédagogique'),
        ('administrative','Information administrative'),
        ('evenement',    'Événement'),
        ('urgent',       'Urgent'),
    ]

    DESTINATAIRE_CHOIX = [
        ('tous',         'Tout le monde'),
        ('enseignants',  'Enseignants uniquement'),
        ('eleves',       'Élèves uniquement'),
        ('parents',      'Parents uniquement'),
        ('personnel',    'Personnel administratif'),
    ]

    titre = models.CharField(
        max_length=200,
        verbose_name='Titre'
    )

    contenu = models.TextField(
        verbose_name='Contenu'
    )

    categorie = models.CharField(
        max_length=20,
        choices=CATEGORIE_CHOIX,
        default='generale',
        verbose_name='Catégorie'
    )

    destinataires = models.CharField(
        max_length=20,
        choices=DESTINATAIRE_CHOIX,
        default='tous',
        verbose_name='Destinataires'
    )

    auteur = models.ForeignKey(
        'core.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='annonces',
        verbose_name='Auteur'
    )

    date_publication = models.DateTimeField(
        default=timezone.now,
        verbose_name='Date de publication'
    )

    date_expiration = models.DateField(
        null=True,
        blank=True,
        verbose_name='Date d\'expiration',
        help_text='Laisser vide pour une annonce permanente'
    )

    est_publiee = models.BooleanField(
        default=True,
        verbose_name='Publiée'
    )

    est_epinglee = models.BooleanField(
        default=False,
        verbose_name='Épinglée en haut'
    )

    piece_jointe = models.FileField(
        upload_to='annonces/%Y/%m/',
        blank=True,
        null=True,
        verbose_name='Pièce jointe'
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name        = 'Annonce'
        verbose_name_plural = 'Annonces'
        ordering            = ['-est_epinglee', '-date_publication']

    def __str__(self):
        return self.titre

    @property
    def est_expiree(self):
        if not self.date_expiration:
            return False
        return timezone.now().date() > self.date_expiration

    @property
    def est_active(self):
        return self.est_publiee and not self.est_expiree


# ============================================================
#  MODÈLE MESSAGE (messagerie interne)
# ============================================================
class Message(models.Model):

    expediteur = models.ForeignKey(
        'core.User',
        on_delete=models.CASCADE,
        related_name='messages_envoyes',
        verbose_name='Expéditeur'
    )

    destinataire = models.ForeignKey(
        'core.User',
        on_delete=models.CASCADE,
        related_name='messages_recus',
        verbose_name='Destinataire'
    )

    sujet = models.CharField(
        max_length=200,
        verbose_name='Sujet'
    )

    contenu = models.TextField(
        verbose_name='Message'
    )

    lu = models.BooleanField(
        default=False,
        verbose_name='Lu'
    )

    date_envoi = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date d\'envoi'
    )

    date_lecture = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Date de lecture'
    )

    # Permet de répondre à un message (chaîne de conversation)
    en_reponse_a = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reponses',
        verbose_name='En réponse à'
    )

    class Meta:
        verbose_name        = 'Message'
        verbose_name_plural = 'Messages'
        ordering            = ['-date_envoi']

    def __str__(self):
        return f"{self.expediteur} → {self.destinataire} : {self.sujet}"

    def marquer_lu(self):
        if not self.lu:
            self.lu          = True
            self.date_lecture = timezone.now()
            self.save(update_fields=['lu', 'date_lecture'])


# ============================================================
#  MODÈLE NOTIFICATION (alertes système)
# ============================================================
class Notification(models.Model):

    TYPE_CHOIX = [
        ('absence',     'Absence détectée'),
        ('note',        'Nouvelle note publiée'),
        ('bulletin',    'Bulletin disponible'),
        ('paiement',    'Paiement à effectuer'),
        ('relance',     'Relance frais de scolarité'),
        ('conge',       'Demande de congé'),
        ('systeme',     'Notification système'),
    ]

    destinataire = models.ForeignKey(
        'core.User',
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='Destinataire'
    )

    type_notification = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        verbose_name='Type'
    )

    titre = models.CharField(
        max_length=200,
        verbose_name='Titre'
    )

    message = models.TextField(
        verbose_name='Message'
    )

    # Lien vers la page concernée (ex: /notes/bulletins/42/)
    lien = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Lien de redirection'
    )

    lu = models.BooleanField(
        default=False,
        verbose_name='Lue'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date de création'
    )

    class Meta:
        verbose_name        = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering            = ['-created_at']

    def __str__(self):
        return f"[{self.get_type_notification_display()}] {self.titre}"

    @classmethod
    def envoyer(cls, destinataire, type_notif, titre, message, lien=''):
        """
        Méthode de classe pour créer facilement une notification.

        UTILISATION depuis n'importe quelle app :
            from apps.communication.models import Notification
            Notification.envoyer(
                destinataire=user,
                type_notif='absence',
                titre='Votre enfant est absent',
                message='Ablassé KABORÉ est absent le 15/10/2024',
                lien='/presences/feuilles/42/'
            )
        """
        return cls.objects.create(
            destinataire=destinataire,
            type_notification=type_notif,
            titre=titre,
            message=message,
            lien=lien,
        )


# ============================================================
#  MODÈLE LOG SMS
# ============================================================
class LogSMS(models.Model):
    """Journal de tous les SMS envoyés aux parents"""

    TYPE_CHOIX = [
        ('absence',     'Signalement absence'),
        ('note',        'Bulletin disponible'),
        ('paiement',    'Relance paiement'),
        ('convocation', 'Convocation parents'),
        ('discipline',  'Sanction / Avertissement'),
        ('autre',       'Autre'),
    ]

    telephone = models.CharField(max_length=20, verbose_name='Numéro destinataire')
    message   = models.TextField(verbose_name='Texte du SMS')
    eleve     = models.ForeignKey('eleves.Eleve', on_delete=models.SET_NULL, null=True, blank=True, related_name='sms_envoyes', verbose_name='Élève concerné')
    type_sms  = models.CharField(max_length=20, choices=TYPE_CHOIX, default='autre', verbose_name='Type')
    CANAL_CHOIX = [('sms', 'SMS'), ('whatsapp', 'WhatsApp')]
    canal     = models.CharField(max_length=10, choices=CANAL_CHOIX, default='sms', verbose_name='Canal')
    succes    = models.BooleanField(default=False, verbose_name='Envoi réussi')
    reference = models.CharField(max_length=100, blank=True, verbose_name='Référence opérateur')
    erreur    = models.CharField(max_length=300, blank=True, verbose_name='Message d\'erreur')
    envoye_le = models.DateTimeField(auto_now_add=True, verbose_name='Date d\'envoi')

    class Meta:
        verbose_name        = 'Log SMS'
        verbose_name_plural = 'Logs SMS'
        ordering            = ['-envoye_le']

    def __str__(self):
        statut = '✓' if self.succes else '✗'
        return f"{statut} SMS → {self.telephone} ({self.get_type_sms_display()})"
