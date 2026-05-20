# ============================================================
#  apps/examens/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html
from .models import SessionExamen, CandidatExamen, SalleExamen, AffectationSalle


class CandidatInline(admin.TabularInline):
    model       = CandidatExamen
    extra       = 0
    fields      = ('eleve', 'numero_table', 'statut_inscription', 'resultat', 'moyenne_examen', 'mention')
    raw_id_fields = ('eleve',)


@admin.register(SessionExamen)
class SessionExamenAdmin(admin.ModelAdmin):
    list_display  = ('libelle', 'type_examen', 'serie', 'annee', 'statut_badge',
                     'nb_candidats_aff', 'taux_reussite_aff')
    list_filter   = ('type_examen', 'statut', 'annee')
    search_fields = ('libelle',)
    inlines       = [CandidatInline]

    def nb_candidats_aff(self, obj):
        return obj.nb_candidats
    nb_candidats_aff.short_description = 'Candidats'

    def taux_reussite_aff(self, obj):
        taux = obj.taux_reussite
        couleur = '#198754' if taux >= 50 else '#dc3545'
        return format_html(
            '<span style="color:{};font-weight:bold">{}%</span>',
            couleur, taux
        )
    taux_reussite_aff.short_description = 'Taux réussite'

    def statut_badge(self, obj):
        couleurs = {
            'preparation': '#6c757d',
            'inscriptions': '#0d6efd',
            'en_cours':    '#f39c12',
            'deliberation': '#e67e22',
            'resultats':   '#198754',
            'archive':     '#adb5bd',
        }
        c = couleurs.get(obj.statut, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;border-radius:4px;font-size:11px">{}</span>',
            c, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


@admin.register(CandidatExamen)
class CandidatExamenAdmin(admin.ModelAdmin):
    list_display  = ('eleve', 'session', 'numero_table', 'statut_inscription', 'resultat_badge', 'moyenne_examen', 'mention')
    list_filter   = ('session', 'resultat', 'statut_inscription')
    search_fields = ('eleve__nom', 'eleve__prenom', 'numero_table')
    raw_id_fields = ('eleve',)

    def resultat_badge(self, obj):
        couleurs = {
            'admis':           '#198754',
            'ajourné':         '#dc3545',
            'admis_rattrapage':'#f39c12',
            'en_attente':      '#6c757d',
        }
        c = couleurs.get(obj.resultat, '#6c757d')
        return format_html(
            '<span style="color:{};font-weight:500">{}</span>',
            c, obj.get_resultat_display()
        )
    resultat_badge.short_description = 'Résultat'
