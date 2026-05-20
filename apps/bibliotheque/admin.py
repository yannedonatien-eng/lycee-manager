# ============================================================
#  apps/bibliotheque/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import CategorieOuvrage, Ouvrage, Pret, Document


@admin.register(CategorieOuvrage)
class CategorieOuvrageAdmin(admin.ModelAdmin):
    list_display = ('nom',)
    search_fields = ('nom',)


@admin.register(Ouvrage)
class OuvrageAdmin(admin.ModelAdmin):
    list_display  = ('titre', 'auteur', 'type_ouvrage', 'categorie', 'nb_exemplaires', 'disponibilite')
    list_filter   = ('type_ouvrage', 'categorie')
    search_fields = ('titre', 'auteur', 'isbn')

    def disponibilite(self, obj):
        dispo = obj.nb_disponibles
        total = obj.nb_exemplaires
        couleur = '#198754' if dispo > 0 else '#dc3545'
        return format_html(
            '<span style="color:{}">{}/{} disponible(s)</span>',
            couleur, dispo, total
        )
    disponibilite.short_description = 'Disponibilité'


@admin.register(Pret)
class PretAdmin(admin.ModelAdmin):
    list_display  = ('ouvrage', 'emprunteur', 'date_pret', 'date_retour_prevue', 'statut_badge', 'retard_badge')
    list_filter   = ('statut',)
    search_fields = ('ouvrage__titre', 'eleve__nom', 'enseignant__user__last_name')
    actions       = ['marquer_rendus']

    def statut_badge(self, obj):
        couleurs = {
            'en_cours': '#0d6efd',
            'rendu':    '#198754',
            'en_retard':'#dc3545',
            'perdu':    '#6c757d',
        }
        return format_html(
            '<span style="color:{};font-weight:500">{}</span>',
            couleurs.get(obj.statut, '#000'), obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def retard_badge(self, obj):
        if obj.est_en_retard:
            return format_html(
                '<span style="color:#dc3545">⚠ {} jour(s)</span>', obj.jours_retard
            )
        return ''
    retard_badge.short_description = 'Retard'

    def marquer_rendus(self, request, queryset):
        for pret in queryset.filter(statut='en_cours'):
            pret.rendre()
        self.message_user(request, "Prêts marqués comme rendus.")
    marquer_rendus.short_description = "Marquer comme rendus"


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display  = ('titre', 'type_doc', 'matiere', 'niveau', 'auteur', 'created_at')
    list_filter   = ('type_doc', 'matiere', 'niveau')
    search_fields = ('titre',)
