# ============================================================
#  apps/presences/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import FeuillePresence, LignePresence, Justification


class LignePresenceInline(admin.TabularInline):
    """Lignes de présence affichées directement dans la feuille"""
    model       = LignePresence
    extra       = 0
    fields      = ('eleve', 'statut', 'minutes_retard', 'observations')
    readonly_fields = ('eleve',)
    # ↑ readonly_fields : on ne peut pas changer l'élève
    #   (il est assigné à la création)


@admin.register(FeuillePresence)
class FeuillePresenceAdmin(admin.ModelAdmin):
    list_display  = (
        'date', 'classe', 'creneau', 'enseignant',
        'nb_presents', 'nb_absents', 'taux_presence_badge', 'statut_badge'
    )
    list_filter   = ('statut', 'date', 'classe__annee_scolaire')
    search_fields = ('classe__niveau__nom', 'classe__lettre')
    date_hierarchy = 'date'
    # ↑ date_hierarchy : ajoute une navigation par date dans l'admin
    inlines       = [LignePresenceInline]

    def taux_presence_badge(self, obj):
        taux   = obj.taux_presence
        couleur = '#198754' if taux >= 80 else '#ffc107' if taux >= 60 else '#dc3545'
        return format_html(
            '<span style="color:{};font-weight:500">{}%</span>',
            couleur, taux
        )
    taux_presence_badge.short_description = 'Taux présence'

    def statut_badge(self, obj):
        couleurs = {
            'ouverte':    ('#0d6efd', 'En cours'),
            'validee':    ('#198754', 'Validée'),
            'verrouilee': ('#6c757d', 'Verrouillée'),
        }
        couleur, label = couleurs.get(obj.statut, ('#6c757d', obj.statut))
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            couleur, label
        )
    statut_badge.short_description = 'Statut'


@admin.register(LignePresence)
class LignePresenceAdmin(admin.ModelAdmin):
    list_display  = ('eleve', 'feuille', 'statut_badge', 'minutes_retard')
    list_filter   = ('statut', 'feuille__date')
    search_fields = ('eleve__nom', 'eleve__prenom', 'eleve__matricule')
    raw_id_fields = ('eleve', 'feuille')

    def statut_badge(self, obj):
        couleurs = {
            'present':         '#198754',
            'absent':          '#dc3545',
            'absent_justifie': '#fd7e14',
            'retard':          '#ffc107',
            'exclu':           '#6f42c1',
            'dispense':        '#6c757d',
        }
        return format_html(
            '<span style="color:{};font-weight:500">{}</span>',
            couleurs.get(obj.statut, '#000'),
            obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


@admin.register(Justification)
class JustificationAdmin(admin.ModelAdmin):
    list_display  = (
        'get_eleve', 'get_date', 'type_justification',
        'statut_badge', 'date_soumission', 'traitee_par'
    )
    list_filter   = ('statut', 'type_justification')
    search_fields = ('ligne_presence__eleve__nom', 'ligne_presence__eleve__prenom')
    readonly_fields = ('date_soumission', 'date_traitement')

    actions = ['accepter_selections', 'refuser_selections']

    def get_eleve(self, obj):
        return obj.ligne_presence.eleve.nom_complet
    get_eleve.short_description = 'Élève'

    def get_date(self, obj):
        return obj.ligne_presence.feuille.date.strftime('%d/%m/%Y')
    get_date.short_description = 'Date absence'

    def statut_badge(self, obj):
        couleurs = {
            'en_attente': ('#ffc107', '#000'),
            'acceptee':   ('#198754', '#fff'),
            'refusee':    ('#dc3545', '#fff'),
        }
        bg, fg = couleurs.get(obj.statut, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def accepter_selections(self, request, queryset):
        """Action admin : accepter plusieurs justifications à la fois"""
        for j in queryset.filter(statut='en_attente'):
            j.accepter(request.user)
        self.message_user(request, f"{queryset.count()} justification(s) acceptée(s).")
    accepter_selections.short_description = "Accepter les justifications sélectionnées"
