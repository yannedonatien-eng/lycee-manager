# ============================================================
#  apps/notes/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import Periode, Note, Bulletin, LigneBulletin


@admin.register(Periode)
class PeriodeAdmin(admin.ModelAdmin):
    list_display  = ('__str__', 'date_debut', 'date_fin', 'est_active', 'bulletins_publies')
    list_filter   = ('annee_scolaire', 'type_periode', 'est_active')
    actions       = ['activer_periode']

    def activer_periode(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Sélectionnez une seule période.", level='error')
            return
        periode = queryset.first()
        periode.est_active = True
        periode.save()
        self.message_user(request, f"Période « {periode} » activée.")
    activer_periode.short_description = "Activer cette période"


class LigneBulletinInline(admin.TabularInline):
    model       = LigneBulletin
    extra       = 0
    fields      = ('matiere', 'moyenne', 'rang_matiere', 'appreciation')
    readonly_fields = ('rang_matiere',)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display  = ('eleve', 'matiere', 'valeur', 'note_sur', 'type_evaluation', 'date_evaluation', 'periode')
    list_filter   = ('periode', 'matiere', 'type_evaluation', 'classe')
    search_fields = ('eleve__nom', 'eleve__prenom', 'eleve__matricule')
    date_hierarchy = 'date_evaluation'
    raw_id_fields  = ('eleve',)


@admin.register(Bulletin)
class BulletinAdmin(admin.ModelAdmin):
    list_display  = (
        'eleve', 'classe', 'periode',
        'moyenne_badge', 'rang', 'effectif_classe',
        'mention', 'est_publie'
    )
    list_filter   = ('periode', 'mention', 'est_publie', 'decision')
    search_fields = ('eleve__nom', 'eleve__prenom')
    raw_id_fields = ('eleve',)
    inlines       = [LigneBulletinInline]
    actions       = ['publier_bulletins', 'depublier_bulletins']

    def moyenne_badge(self, obj):
        if not obj.moyenne_generale:
            return '—'
        moy    = float(obj.moyenne_generale)
        couleur = '#198754' if moy >= 10 else '#dc3545'
        return format_html(
            '<span style="color:{};font-weight:bold">{}/20</span>',
            couleur, obj.moyenne_generale
        )
    moyenne_badge.short_description = 'Moyenne'

    def publier_bulletins(self, request, queryset):
        queryset.update(est_publie=True)
        self.message_user(request, f"{queryset.count()} bulletin(s) publié(s).")
    publier_bulletins.short_description = "Publier les bulletins sélectionnés"

    def depublier_bulletins(self, request, queryset):
        queryset.update(est_publie=False)
        self.message_user(request, f"{queryset.count()} bulletin(s) dépublié(s).")
    depublier_bulletins.short_description = "Dépublier les bulletins sélectionnés"
