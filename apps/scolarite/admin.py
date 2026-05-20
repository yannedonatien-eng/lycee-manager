# ============================================================
#  apps/scolarite/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from django.db.models import Sum
from .models import TarifScolarite, FraisScolarite, Paiement, Echeancier


@admin.register(TarifScolarite)
class TarifScolariteAdmin(admin.ModelAdmin):
    list_display  = (
        'niveau', 'annee_scolaire',
        'montant_total_fmt', 'frais_inscription_fmt',
        'nb_tranches', 'montant_tranche_fmt'
    )
    list_filter   = ('annee_scolaire', 'niveau')

    def montant_total_fmt(self, obj):
        return f"{int(obj.montant_total):,} FCFA".replace(',', ' ')
    montant_total_fmt.short_description = 'Frais totaux'

    def frais_inscription_fmt(self, obj):
        return f"{int(obj.frais_inscription):,} FCFA".replace(',', ' ')
    frais_inscription_fmt.short_description = 'Frais inscription'

    def montant_tranche_fmt(self, obj):
        return f"{int(obj.montant_par_tranche):,} FCFA".replace(',', ' ')
    montant_tranche_fmt.short_description = 'Par tranche'


class PaiementInline(admin.TabularInline):
    model       = Paiement
    extra       = 0
    fields      = ('montant', 'mode_paiement', 'date_paiement', 'numero_recu', 'encaisse_par')
    readonly_fields = ('numero_recu',)


class EcheancierInline(admin.TabularInline):
    model   = Echeancier
    extra   = 0
    fields  = ('numero_tranche', 'montant', 'date_echeance', 'statut')


@admin.register(FraisScolarite)
class FraisScolariteAdmin(admin.ModelAdmin):
    list_display  = (
        'eleve', 'annee_scolaire',
        'montant_du_fmt', 'montant_paye_fmt',
        'solde_restant_fmt', 'taux_paiement_badge',
        'statut_badge', 'est_en_retard_badge'
    )
    list_filter   = ('statut', 'annee_scolaire', 'tarif__niveau')
    search_fields = ('eleve__nom', 'eleve__prenom', 'eleve__matricule')
    raw_id_fields = ('eleve',)
    inlines       = [PaiementInline, EcheancierInline]

    def montant_du_fmt(self, obj):
        return f"{int(obj.montant_du):,} F".replace(',', ' ')
    montant_du_fmt.short_description = 'Montant dû'

    def montant_paye_fmt(self, obj):
        return format_html(
            '<span style="color:#198754">{} F</span>',
            f"{int(obj.montant_paye):,}".replace(',', ' ')
        )
    montant_paye_fmt.short_description = 'Payé'

    def solde_restant_fmt(self, obj):
        solde = obj.solde_restant
        couleur = '#dc3545' if solde > 0 else '#198754'
        return format_html(
            '<span style="color:{};font-weight:500">{} F</span>',
            couleur,
            f"{int(solde):,}".replace(',', ' ')
        )
    solde_restant_fmt.short_description = 'Solde restant'

    def taux_paiement_badge(self, obj):
        taux    = obj.taux_paiement
        couleur = '#198754' if taux >= 100 else '#ffc107' if taux >= 50 else '#dc3545'
        return format_html(
            '<div style="background:#e9ecef;border-radius:4px;width:80px;height:14px;display:inline-block">'
            '<div style="background:{};width:{}%;height:100%;border-radius:4px"></div>'
            '</div> <span style="font-size:11px">{}%</span>',
            couleur, min(taux, 100), taux
        )
    taux_paiement_badge.short_description = 'Taux'

    def statut_badge(self, obj):
        couleurs = {
            'non_paye':       ('#dc3545', '#fff'),
            'partiel':        ('#ffc107', '#000'),
            'solde':          ('#198754', '#fff'),
            'exonere':        ('#0d6efd', '#fff'),
            'en_contentieux': ('#6c757d', '#fff'),
        }
        bg, fg = couleurs.get(obj.statut, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def est_en_retard_badge(self, obj):
        if obj.est_en_retard:
            return format_html(
                '<span style="color:#dc3545;font-size:18px" title="En retard">⚠</span>'
            )
        return ''
    est_en_retard_badge.short_description = ''


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display  = (
        'numero_recu', 'get_eleve', 'montant_fmt',
        'mode_paiement', 'date_paiement', 'encaisse_par'
    )
    list_filter   = ('mode_paiement', 'date_paiement')
    search_fields = (
        'numero_recu',
        'frais__eleve__nom', 'frais__eleve__prenom'
    )
    date_hierarchy = 'date_paiement'
    readonly_fields = ('numero_recu', 'created_at')

    def get_eleve(self, obj):
        return obj.frais.eleve.nom_complet
    get_eleve.short_description = 'Élève'

    def montant_fmt(self, obj):
        return format_html(
            '<strong style="color:#198754">{} FCFA</strong>',
            f"{int(obj.montant):,}".replace(',', ' ')
        )
    montant_fmt.short_description = 'Montant'
