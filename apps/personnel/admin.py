# ============================================================
#  apps/personnel/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import (
    Categorie, Enseignant, PersonnelAdmin,
    Contrat, CongeAbsence,
    TauxVacataire, ReleverHeuresVacataire,
)


# ============================================================
#  CATÉGORIES
# ============================================================

@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display  = ('nom', 'type_personnel', 'salaire_base_formate', 'heures_reglementaires')
    list_filter   = ('type_personnel',)
    search_fields = ('nom',)

    def salaire_base_formate(self, obj):
        return f"{int(obj.salaire_base):,} FCFA".replace(',', ' ')
    salaire_base_formate.short_description = 'Salaire de base'


# ============================================================
#  INLINES
# ============================================================

class ContratInline(admin.TabularInline):
    model   = Contrat
    extra   = 0
    fields  = ('type_contrat', 'date_debut', 'date_fin', 'salaire_contractuel', 'statut')


class CongeInline(admin.TabularInline):
    model   = CongeAbsence
    extra   = 0
    fields  = ('type_conge', 'date_debut', 'date_fin', 'statut', 'nb_jours_aff')
    readonly_fields = ('nb_jours_aff',)

    def nb_jours_aff(self, obj):
        return f"{obj.nb_jours} jour(s)"
    nb_jours_aff.short_description = 'Durée'


# ============================================================
#  ENSEIGNANTS
# ============================================================

@admin.register(Enseignant)
class EnseignantAdmin(admin.ModelAdmin):
    list_display  = (
        'photo_mini', 'nom_complet', 'matricule',
        'specialite', 'categorie', 'heures_semaine',
        'type_contrat_badge', 'heures_sup_badge',
        'statut_badge', 'anciennete_annees'
    )
    list_filter   = ('statut', 'categorie', 'diplome')
    search_fields = ('user__last_name', 'user__first_name', 'matricule', 'specialite')
    raw_id_fields = ('user',)
    filter_horizontal = ('matieres',)
    inlines       = [ContratInline, CongeInline]

    fieldsets = (
        ('Identité', {
            'fields': ('user', 'photo', 'matricule', 'statut')
        }),
        ('Profil professionnel', {
            'fields': ('categorie', 'specialite', 'matieres', 'diplome', 'heures_semaine')
        }),
        ('Dates', {
            'fields': ('date_prise_service', 'date_naissance')
        }),
        ('Informations bancaires', {
            'fields': ('banque', 'numero_compte'),
            'classes': ('collapse',),
        }),
        ('Observations', {
            'fields': ('observations',),
            'classes': ('collapse',),
        }),
    )

    def photo_mini(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" style="width:32px;height:32px;'
                'border-radius:50%;object-fit:cover">',
                obj.photo.url
            )
        initiales = (
            f"{obj.user.last_name[0]}{obj.user.first_name[0]}"
            if obj.user.last_name and obj.user.first_name else "?"
        )
        return format_html(
            '<div style="width:32px;height:32px;border-radius:50%;'
            'background:#3498db;color:white;display:flex;align-items:center;'
            'justify-content:center;font-size:11px;font-weight:bold">{}</div>',
            initiales
        )
    photo_mini.short_description = ''

    def type_contrat_badge(self, obj):
        contrat = obj.contrats.filter(statut='actif').first()
        if not contrat:
            return mark_safe('<span style="color:#aaa;font-size:11px">—</span>')
        couleurs = {
            'cdi':       ('#198754', '#fff'),
            'cdd':       ('#0d6efd', '#fff'),
            'vacataire': ('#f39c12', '#000'),
            'stagiaire': ('#6c757d', '#fff'),
        }
        bg, fg = couleurs.get(contrat.type_contrat, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, contrat.get_type_contrat_display()
        )
    type_contrat_badge.short_description = 'Contrat'

    def heures_sup_badge(self, obj):
        sup = obj.heures_sup_semaine
        if sup > 0:
            return format_html(
                '<span style="background:#f39c12;color:white;padding:2px 8px;'
                'border-radius:4px;font-size:11px">+{}h sup</span>',
                sup
            )
        return mark_safe('<span style="color:#aaa;font-size:11px">—</span>')
    heures_sup_badge.short_description = 'H. sup'

    def statut_badge(self, obj):
        couleurs = {
            'actif':       '#198754',
            'conge':       '#0d6efd',
            'suspendu':    '#dc3545',
            'retraite':    '#6c757d',
            'demissionne': '#6c757d',
        }
        couleur = couleurs.get(obj.statut, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            couleur, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


# ============================================================
#  PERSONNEL ADMINISTRATIF
# ============================================================

@admin.register(PersonnelAdmin)
class PersonnelAdminAdmin(admin.ModelAdmin):
    list_display  = ('nom_complet', 'matricule', 'poste', 'categorie', 'statut_badge')
    list_filter   = ('poste', 'statut', 'categorie')
    search_fields = ('user__last_name', 'user__first_name', 'matricule')
    inlines       = [ContratInline, CongeInline]

    def statut_badge(self, obj):
        couleur = '#198754' if obj.statut == 'actif' else '#6c757d'
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            couleur, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


# ============================================================
#  CONTRATS
# ============================================================

@admin.register(Contrat)
class ContratAdmin(admin.ModelAdmin):
    list_display  = (
        '__str__', 'type_contrat_badge', 'date_debut',
        'date_fin', 'salaire_formate', 'statut_badge', 'jours_restants'
    )
    list_filter   = ('type_contrat', 'statut')
    search_fields = ('enseignant__user__last_name', 'personnel_admin__user__last_name')

    def type_contrat_badge(self, obj):
        couleurs = {
            'cdi':       ('#198754', '#fff'),
            'cdd':       ('#0d6efd', '#fff'),
            'vacataire': ('#f39c12', '#000'),
            'stagiaire': ('#6c757d', '#fff'),
        }
        bg, fg = couleurs.get(obj.type_contrat, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_type_contrat_display()
        )
    type_contrat_badge.short_description = 'Type'

    def salaire_formate(self, obj):
        return f"{int(obj.salaire_contractuel):,} FCFA".replace(',', ' ')
    salaire_formate.short_description = 'Salaire'

    def statut_badge(self, obj):
        couleur = '#198754' if obj.statut == 'actif' else '#6c757d'
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            couleur, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def jours_restants(self, obj):
        jours = obj.jours_restants
        if jours is None:
            return '∞ CDI'
        if jours < 0:
            return mark_safe('<span style="color:#dc3545">Expiré</span>')
        if jours < 30:
            return format_html('<span style="color:#f39c12">{} j</span>', jours)
        return f"{jours} j"
    jours_restants.short_description = 'Jours restants'


# ============================================================
#  CONGÉS & ABSENCES
# ============================================================

@admin.register(CongeAbsence)
class CongeAbsenceAdmin(admin.ModelAdmin):
    list_display  = (
        'agent', 'type_conge', 'date_debut',
        'date_fin', 'nb_jours_aff', 'statut_badge'
    )
    list_filter   = ('statut', 'type_conge')
    search_fields = (
        'enseignant__user__last_name',
        'personnel_admin__user__last_name'
    )
    actions = ['approuver_conges', 'refuser_conges']

    def nb_jours_aff(self, obj):
        return f"{obj.nb_jours} jour(s)"
    nb_jours_aff.short_description = 'Durée'

    def statut_badge(self, obj):
        couleurs = {
            'en_attente': ('#ffc107', '#000'),
            'approuve':   ('#198754', '#fff'),
            'refuse':     ('#dc3545', '#fff'),
            'annule':     ('#6c757d', '#fff'),
        }
        bg, fg = couleurs.get(obj.statut, ('#6c757d', '#fff'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            bg, fg, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'

    def approuver_conges(self, request, queryset):
        nb = queryset.filter(statut='en_attente').update(statut='approuve')
        self.message_user(request, f"{nb} congé(s) approuvé(s).")
    approuver_conges.short_description = "✓ Approuver les congés sélectionnés"

    def refuser_conges(self, request, queryset):
        nb = queryset.filter(statut='en_attente').update(statut='refuse')
        self.message_user(request, f"{nb} congé(s) refusé(s).")
    refuser_conges.short_description = "✗ Refuser les congés sélectionnés"


# ============================================================
#  TAUX VACATAIRES
# ============================================================

@admin.register(TauxVacataire)
class TauxVacataireAdmin(admin.ModelAdmin):
    list_display  = ('categorie', 'taux_horaire_formate', 'taux_preparation_formate')
    search_fields = ('categorie__nom',)

    def taux_horaire_formate(self, obj):
        return format_html(
            '<strong style="color:#f39c12">{} FCFA/h</strong>',
            f"{int(obj.taux_horaire):,}".replace(',', ' ')
        )
    taux_horaire_formate.short_description = 'Taux cours'

    def taux_preparation_formate(self, obj):
        if obj.taux_preparation > 0:
            return f"{int(obj.taux_preparation):,} FCFA/h".replace(',', ' ')
        return mark_safe('<span style="color:#aaa">—</span>')
    taux_preparation_formate.short_description = 'Taux préparation'


# ============================================================
#  RELEVÉS D'HEURES VACATAIRES
# ============================================================

@admin.register(ReleverHeuresVacataire)
class ReleverHeuresVacataireAdmin(admin.ModelAdmin):
    list_display  = (
        'enseignant', 'mois_annee', 'heures_cours',
        'heures_absence', 'heures_nettes_aff',
        'montant_aff', 'valide_badge'
    )
    list_filter   = ('mois', 'annee', 'valide', 'annee_scolaire')
    search_fields = ('enseignant__user__last_name', 'enseignant__user__first_name')
    readonly_fields = ('montant_aff', 'heures_nettes_aff', 'valide_par')
    actions       = ['valider_releves']

    fieldsets = (
        ('Enseignant', {
            'fields': ('enseignant', 'annee_scolaire', 'mois', 'annee')
        }),
        ('Heures', {
            'fields': (
                'heures_cours', 'heures_absence',
                'heures_nettes_aff', 'heures_preparation'
            )
        }),
        ('Montant calculé', {
            'fields': ('montant_aff',)
        }),
        ('Validation', {
            'fields': ('valide', 'valide_par', 'observations')
        }),
    )

    def mois_annee(self, obj):
        return f"{obj.get_mois_display()} {obj.annee}"
    mois_annee.short_description = 'Période'

    def heures_nettes_aff(self, obj):
        return f"{obj.heures_nettes} h"
    heures_nettes_aff.short_description = 'Heures nettes'

    def montant_aff(self, obj):
        montant = obj.montant_total
        if montant > 0:
            return format_html(
                '<strong style="color:#198754">{} FCFA</strong>',
                f"{int(montant):,}".replace(',', ' ')
            )
        return mark_safe('<span style="color:#dc3545">Taux non défini</span>')
    montant_aff.short_description = 'Montant à payer'

    def valide_badge(self, obj):
        if obj.valide:
            return mark_safe(
                '<span style="background:#198754;color:white;padding:2px 8px;'
                'border-radius:4px;font-size:11px">✓ Validé</span>'
            )
        return mark_safe(
            '<span style="background:#ffc107;color:#000;padding:2px 8px;'
            'border-radius:4px;font-size:11px">En attente</span>'
        )
    valide_badge.short_description = 'Statut'

    def valider_releves(self, request, queryset):
        nb = queryset.filter(valide=False).update(
            valide=True, valide_par=request.user
        )
        self.message_user(request, f"{nb} relevé(s) validé(s).")
    valider_releves.short_description = "✓ Valider les relevés sélectionnés"
