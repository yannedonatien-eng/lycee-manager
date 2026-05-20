# ============================================================
#  apps/discipline/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html
from .models import Incident, Sanction, ConvocationParent, ConseilDiscipline


class SanctionInline(admin.TabularInline):
    model  = Sanction
    extra  = 0
    fields = ('type_sanction', 'date_sanction', 'nb_jours_exclusion', 'statut', 'prononcee_par')


class ConvocationInline(admin.TabularInline):
    model  = ConvocationParent
    extra  = 0
    fields = ('date_convocation', 'heure_convocation', 'motif', 'statut', 'sms_envoye')


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display  = ('eleve', 'type_incident', 'gravite_badge', 'date_incident', 'traite_badge', 'nb_sanctions')
    list_filter   = ('type_incident', 'gravite', 'traite')
    search_fields = ('eleve__nom', 'eleve__prenom', 'description')
    date_hierarchy = 'date_incident'
    raw_id_fields  = ('eleve',)
    inlines       = [SanctionInline, ConvocationInline]

    def gravite_badge(self, obj):
        couleurs = {1: '#198754', 2: '#f39c12', 3: '#e67e22', 4: '#dc3545'}
        labels   = {1: 'Légère', 2: 'Modérée', 3: 'Grave', 4: 'Très grave'}
        c = couleurs.get(obj.gravite, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 6px;border-radius:4px;font-size:11px">{}</span>',
            c, labels.get(obj.gravite, '?')
        )
    gravite_badge.short_description = 'Gravité'

    def traite_badge(self, obj):
        if obj.traite:
            return format_html('<span style="color:#198754">✓ Traité</span>')
        return format_html('<span style="color:#dc3545">⚠ En attente</span>')
    traite_badge.short_description = 'Statut'

    def nb_sanctions(self, obj):
        return obj.sanctions.count()
    nb_sanctions.short_description = 'Sanctions'


@admin.register(Sanction)
class SanctionAdmin(admin.ModelAdmin):
    list_display  = ('eleve', 'type_sanction', 'date_sanction', 'nb_jours_exclusion', 'statut', 'parent_informe')
    list_filter   = ('type_sanction', 'statut', 'parent_informe')
    search_fields = ('incident__eleve__nom', 'incident__eleve__prenom')

    def eleve(self, obj):
        return obj.incident.eleve.nom_complet
    eleve.short_description = 'Élève'


@admin.register(ConvocationParent)
class ConvocationParentAdmin(admin.ModelAdmin):
    list_display  = ('get_eleve', 'date_convocation', 'heure_convocation', 'motif', 'statut', 'sms_envoye')
    list_filter   = ('statut', 'sms_envoye')

    def get_eleve(self, obj):
        return obj.incident.eleve.nom_complet
    get_eleve.short_description = 'Élève'
