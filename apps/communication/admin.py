# ============================================================
#  apps/communication/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import Annonce, Message, Notification


@admin.register(Annonce)
class AnnonceAdmin(admin.ModelAdmin):
    list_display  = ('titre', 'categorie_badge', 'destinataires', 'auteur', 'date_publication', 'est_epinglee', 'statut_badge')
    list_filter   = ('categorie', 'destinataires', 'est_publiee', 'est_epinglee')
    search_fields = ('titre', 'contenu')
    date_hierarchy = 'date_publication'

    def categorie_badge(self, obj):
        couleurs = {
            'urgent':       '#dc3545',
            'pedagogique':  '#0d6efd',
            'administrative':'#6c757d',
            'evenement':    '#198754',
            'generale':     '#6f42c1',
        }
        couleur = couleurs.get(obj.categorie, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:4px;font-size:11px">{}</span>',
            couleur, obj.get_categorie_display()
        )
    categorie_badge.short_description = 'Catégorie'

    def statut_badge(self, obj):
        if obj.est_active:
            return mark_safe('<span style="color:#198754">● Active</span>')
        return mark_safe('<span style="color:#dc3545">● Expirée</span>')
    statut_badge.short_description = 'Statut'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display  = ('sujet', 'expediteur', 'destinataire', 'date_envoi', 'lu')
    list_filter   = ('lu',)
    search_fields = ('sujet', 'expediteur__last_name', 'destinataire__last_name')
    date_hierarchy = 'date_envoi'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display  = ('titre', 'type_notification', 'destinataire', 'lu', 'created_at')
    list_filter   = ('type_notification', 'lu')
    search_fields = ('titre', 'destinataire__last_name')
    actions       = ['marquer_lues']

    def marquer_lues(self, request, queryset):
        queryset.update(lu=True)
        self.message_user(request, f"{queryset.count()} notification(s) marquée(s) comme lues.")
    marquer_lues.short_description = "Marquer comme lues"
