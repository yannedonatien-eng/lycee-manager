# ============================================================
#  apps/eleves/admin.py
#  Configuration de l'interface d'administration pour les élèves
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from django.db.models import Count

from .models import Niveau, Classe, Eleve, Tuteur, Inscription, LienFamilial


# ============================================================
#  INLINE : Inscriptions dans la fiche élève
# ============================================================
class InscriptionInline(admin.TabularInline):
    """
    Un "Inline" affiche des objets liés DIRECTEMENT dans
    la page d'édition d'un autre objet.

    Ici : quand on édite un élève, on voit aussi
    toutes ses inscriptions sur la même page.

    TabularInline = affichage en tableau (lignes et colonnes)
    StackedInline = affichage en blocs empilés
    """
    model       = Inscription
    extra       = 1
    # ↑ extra = nombre de lignes vides affichées pour en ajouter
    fields      = ('annee_scolaire', 'classe', 'resultat', 'actif')
    readonly_fields = ('created_at',)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'classe__niveau', 'annee_scolaire'
        )


class LienFamilialInline(admin.TabularInline):
    """Affiche les tuteurs directement dans la fiche élève"""
    model   = LienFamilial
    extra   = 1
    fields  = ('tuteur', 'est_principal', 'peut_recuperer')
    autocomplete_fields = ['tuteur']
    # ↑ autocomplete_fields : active la recherche par auto-complétion
    #   pour le champ tuteur (nécessite search_fields dans TuteurAdmin)


# ============================================================
#  ADMIN : NIVEAU
# ============================================================
@admin.register(Niveau)
class NiveauAdmin(admin.ModelAdmin):
    list_display  = ('nom', 'get_nom_display', 'ordre', 'nb_classes')
    ordering      = ['ordre']

    def nb_classes(self, obj):
        return obj.classes.count()
    nb_classes.short_description = 'Nombre de classes'


# ============================================================
#  ADMIN : CLASSE
# ============================================================
@admin.register(Classe)
class ClasseAdmin(admin.ModelAdmin):
    list_display  = (
        'nom_complet', 'serie', 'annee_scolaire',
        'effectif_actuel', 'effectif_max', 'taux_remplissage',
        'professeur_principal'
    )
    list_filter   = ('annee_scolaire', 'niveau', 'serie')
    search_fields = ('niveau__nom', 'lettre')
    raw_id_fields = ('professeur_principal',)
    # ↑ raw_id_fields : remplace la liste déroulante par un champ
    #   de recherche (utile quand il y a beaucoup d'enseignants)

    def taux_remplissage(self, obj):
        """Affiche le taux de remplissage avec une barre de progression"""
        taux = (obj.effectif_actuel / obj.effectif_max * 100) if obj.effectif_max else 0
        couleur = '#198754' if taux < 80 else '#ffc107' if taux < 95 else '#dc3545'
        return format_html(
            '<div style="background:#e9ecef;border-radius:4px;width:100px;height:16px">'
            '<div style="background:{};width:{}%;height:100%;border-radius:4px"></div>'
            '</div> {}%',
            couleur, min(taux, 100), int(taux)
        )
    taux_remplissage.short_description = 'Remplissage'


# ============================================================
#  ADMIN : TUTEUR
# ============================================================
@admin.register(Tuteur)
class TuteurAdmin(admin.ModelAdmin):
    list_display  = ('nom_complet', 'lien_parente_display', 'telephone', 'email', 'nb_enfants')
    search_fields = ('nom', 'prenom', 'telephone', 'email')
    # ↑ search_fields est OBLIGATOIRE pour autocomplete_fields dans d'autres admin
    list_filter   = ('lien_parente',)

    def lien_parente_display(self, obj):
        return obj.get_lien_parente_display()
    lien_parente_display.short_description = 'Lien'

    def nb_enfants(self, obj):
        return obj.eleves.count()
    nb_enfants.short_description = 'Nb enfants'


# ============================================================
#  ADMIN : ÉLÈVE
# ============================================================
@admin.register(Eleve)
class EleveAdmin(admin.ModelAdmin):

    # Colonnes affichées dans la liste
    list_display = (
        'photo_miniature', 'matricule',
        'nom', 'prenom', 'sexe',
        'classe_actuelle', 'statut_badge',
        'age', 'date_inscription'
    )

    # Filtres latéraux
    list_filter = ('statut', 'sexe', 'est_redoublant')

    # Champs de recherche
    search_fields = ('nom', 'prenom', 'matricule')

    # Champs en lecture seule
    readonly_fields = ('matricule', 'created_at', 'updated_at', 'age')

    # Formulaire d'édition organisé en sections
    fieldsets = (
        ('Identité', {
            'fields': (
                'matricule', 'photo',
                ('nom', 'prenom'),
                ('sexe', 'date_naissance', 'lieu_naissance'),
                'nationalite',
            )
        }),
        ('Statut scolaire', {
            'fields': (
                ('statut', 'est_redoublant'),
                'date_inscription',
            )
        }),
        ('Santé', {
            'fields': ('groupe_sanguin', 'allergies'),
            'classes': ('collapse',),
            # ↑ classes=('collapse',) : section réduite par défaut
        }),
        ('Compte utilisateur', {
            'fields': ('user',),
            'classes': ('collapse',),
        }),
        ('Informations système', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    # Formulaires intégrés
    inlines = [InscriptionInline, LienFamilialInline]

    def photo_miniature(self, obj):
        """Affiche la photo de l'élève en miniature dans la liste"""
        if obj.photo:
            return format_html(
                '<img src="{}" style="width:36px;height:36px;'
                'border-radius:50%;object-fit:cover">',
                obj.photo.url
            )
        # Photo par défaut avec initiales
        initiales = f"{obj.nom[0]}{obj.prenom[0]}" if obj.nom and obj.prenom else "?"
        return format_html(
            '<div style="width:36px;height:36px;border-radius:50%;'
            'background:#6c757d;color:white;display:flex;align-items:center;'
            'justify-content:center;font-size:12px;font-weight:bold">{}</div>',
            initiales
        )
    photo_miniature.short_description = ''

    def statut_badge(self, obj):
        couleurs = {
            'actif':     '#198754',
            'transfere': '#0d6efd',
            'exclu':     '#dc3545',
            'diplome':   '#6f42c1',
            'abandonne': '#6c757d',
        }
        couleur = couleurs.get(obj.statut, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            couleur, obj.get_statut_display()
        )
    statut_badge.short_description = 'Statut'


# ============================================================
#  ADMIN : INSCRIPTION
# ============================================================
@admin.register(Inscription)
class InscriptionAdmin(admin.ModelAdmin):
    list_display  = (
        'eleve', 'classe', 'annee_scolaire',
        'resultat', 'actif', 'date_inscription'
    )
    list_filter   = ('annee_scolaire', 'resultat', 'actif', 'classe__niveau')
    search_fields = ('eleve__nom', 'eleve__prenom', 'eleve__matricule')
    raw_id_fields = ('eleve',)
    # ↑ raw_id_fields pour éviter une liste déroulante trop longue
    #   quand il y a des centaines d'élèves
