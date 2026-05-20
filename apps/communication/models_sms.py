# ============================================================
#  AJOUTER CE CODE À LA FIN DE apps/communication/models.py
# ============================================================

from django.db import models
from django.utils import timezone


class LogSMS(models.Model):
    """
    Journal de tous les SMS envoyés.
    Permet de tracer les communications avec les parents
    et de relancer en cas d'échec.
    """

    TYPE_CHOIX = [
        ('absence',     'Signalement absence'),
        ('note',        'Bulletin disponible'),
        ('paiement',    'Relance paiement'),
        ('convocation', 'Convocation parents'),
        ('discipline',  'Sanction / Avertissement'),
        ('autre',       'Autre'),
    ]

    telephone = models.CharField(
        max_length=20,
        verbose_name='Numéro destinataire'
    )

    message = models.TextField(
        verbose_name='Texte du SMS'
    )

    eleve = models.ForeignKey(
        'eleves.Eleve',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sms_envoyes',
        verbose_name='Élève concerné'
    )

    type_sms = models.CharField(
        max_length=20,
        choices=TYPE_CHOIX,
        default='autre',
        verbose_name='Type'
    )

    succes = models.BooleanField(
        default=False,
        verbose_name='Envoi réussi'
    )

    reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Référence opérateur'
    )

    erreur = models.CharField(
        max_length=300,
        blank=True,
        verbose_name='Message d\'erreur'
    )

    envoye_le = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date d\'envoi'
    )

    class Meta:
        verbose_name        = 'Log SMS'
        verbose_name_plural = 'Logs SMS'
        ordering            = ['-envoye_le']

    def __str__(self):
        statut = '✓' if self.succes else '✗'
        return f"{statut} SMS → {self.telephone} ({self.get_type_sms_display()})"
