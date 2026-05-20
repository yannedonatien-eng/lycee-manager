# ============================================================
#  apps/paie/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from django.db.models import Sum
from .models import RubriquePaie, BulletinSalaire, LigneBulletin, VirementSalaire


@admin.register(RubriquePaie)
class RubriquePaieAdmin(admin.ModelAdmin):
    list_display  = (
        'code', 'nom', 'type_badge',
        'mode_calcul', 'montant_ou_taux',
        'est_imposable', 'ordre_affichage', 'est_active'
    )
    list_filter   = ('type_rubrique', 'mode_calcul', 'est_active', 'est_imposable')
    search_fields = ('code', 'nom')
    ordering      = ['ordre_affichage']

    def type_badge(self, obj):
        if obj.type_rubrique == 'gain':
            return format_html(
                '<span style="background:#198754;color:white;padding:2px 8px;'
                'border-radius:4px;font-size:11px">+ Gain</span>'
            )
        return format_html(
            '<span style="background:#dc3545;color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">- Retenue</span>'
        )
    type_badge.short_description = 'Type'

    def montant_ou_taux(self, obj):
        if obj.mode_calcul == 'fixe':
            return f"{int(obj.montant_fixe):,} FCFA".replace(',', ' ')
        elif obj.mode_calcul == 'pourcentage':
            return f"{obj.taux_pourcentage}%"
        return 'Calculé'
    montant_ou_taux.short_description = 'Valeur'


class LigneBulletinInline(admin.TabularInline):
    model       = LigneBulletin
    extra       = 0
    fields      = ('rubrique', 'montant', 'detail_calcul')
    readonly_fields = ('rubrique',)


@admin.register(BulletinSalaire)
class BulletinSalaireAdmin(admin.ModelAdmin):
    list_display  = (
        'nom_agent', 'periode_label',
        'salaire_base_fmt', 'total_gains_fmt',
        'total_retenues_fmt', 'net_fmt',
        'statut_badge'
    )
    list_filter   = ('statut', 'mois', 'annee', 'annee_scolaire')
    search_fields = (
        'enseignant__user__last_name',
        'personnel_admin__user__last_name'
    )
    inlines       = [LigneBulletinInline]
    actions       = ['valider_bulletins', 'marquer_payes']

    readonly_fields = (
        'total_gains', 'total_retenues', 'net_a_payer',
        'created_at', 'updated_at', 'genere_par', 'valide_par'
    )

    def salaire_base_fmt(self, obj):
        return f"{int(obj.salaire_base):,} F".replace(',', ' ')
    salaire_base_fmt.short_description = 'Salaire base'

    def total_gains_fmt(self, obj):
        return format_html(
            '<span style="color:#198754">{} F</span>',
            f"{int(obj.total_gains):,}".replace(',', ' ')
        )
    total_gains_fmt.short_description = 'Total gains'

    def total_retenues_fmt(self, obj):
        return format_html(
            '<span style="color:#dc3545">-{} F</span>',
            f"{int(obj.total_retenues):,}".replace(',', ' ')
        )
    total_retenues_fmt.short_description = 'Total retenues'

    def net_fmt(self, obj):
        return format_html(
            '<strong>{} FCFA</strong>',
            f"{int(obj.net_a_payer):,}".replace(',', ' ')
        )
    net_fmt.short_description = 'Net à payer'

    def statut_badge(self, obj):
        couleurs = {
            'brouillon': ('#6c757d', '#fff'),
            'valide':    ('#0d6efd', '#fff'),
            'paye':      ('#198754', '#fff'),
            'annule':    ('#dc3545', '#fff'),
        }
        bg, fg = couleurs.get(obj.statut, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def valider_bulletins(self, request, queryset):
        nb = queryset.filter(statut='brouillon').update(
            statut='valide', valide_par=request.user
        )
        self.message_user(request, f"{nb} bulletin(s) validé(s).")
    valider_bulletins.short_description = "Valider les bulletins sélectionnés"

    def marquer_payes(self, request, queryset):
        nb = queryset.filter(statut='valide').update(statut='paye')
        self.message_user(request, f"{nb} bulletin(s) marqué(s) comme payé(s).")
    marquer_payes.short_description = "Marquer comme payés"


@admin.register(VirementSalaire)
class VirementSalaireAdmin(admin.ModelAdmin):
    list_display  = (
        'date_virement', 'montant_total_fmt',
        'mode_paiement', 'reference',
        'nb_bulletins', 'statut_badge'
    )
    list_filter   = ('statut', 'mode_paiement', 'date_virement')
    filter_horizontal = ('bulletins',)

    def montant_total_fmt(self, obj):
        return f"{int(obj.montant_total):,} FCFA".replace(',', ' ')
    montant_total_fmt.short_description = 'Montant'

    def nb_bulletins(self, obj):
        return obj.bulletins.count()
    nb_bulletins.short_description = 'Nb agents'

    def statut_badge(self, obj):
        couleurs = {
            'en_attente': ('#ffc107', '#000'),
            'effectue':   ('#198754', '#fff'),
            'rejete':     ('#dc3545', '#fff'),
        }
        bg, fg = couleurs.get(obj.statut, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'
