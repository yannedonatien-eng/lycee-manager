# ============================================================
#  apps/core/admin.py
#  Configuration de l'interface d'administration Django
#
#  L'interface d'administration (/admin/) est générée
#  automatiquement par Django. Ce fichier permet de la
#  personnaliser : colonnes affichées, filtres, recherche...
# ============================================================

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html, mark_safe

from .models import User, AnneeScolaire, Lycee


# ============================================================
#  ADMIN : UTILISATEUR
# ============================================================
@admin.register(User)
# ↑ @admin.register() est un décorateur qui enregistre le modèle
#   dans l'admin. Équivalent à : admin.site.register(User, UserAdmin)

class UserAdmin(BaseUserAdmin):
    """
    On hérite de BaseUserAdmin pour garder la gestion des mots de passe,
    des groupes et permissions de Django, et on ajoute nos champs.
    """

    # Colonnes affichées dans la liste des utilisateurs
    list_display = (
        'username', 'get_full_name', 'email',
        'role_badge', 'telephone', 'is_active'
    )

    # Filtres dans la colonne de droite
    list_filter = ('role', 'is_active', 'is_staff')

    # Champs utilisables dans la barre de recherche
    search_fields = ('username', 'first_name', 'last_name', 'email', 'telephone')

    # Tri par défaut
    ordering = ('last_name', 'first_name')

    # Champs ajoutés au formulaire d'édition de l'utilisateur
    # On ajoute notre section personnalisée aux sections de BaseUserAdmin
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations lycée', {
            'fields': ('role', 'telephone', 'photo'),
            'description': 'Champs spécifiques au gestionnaire de lycée'
        }),
    )

    # Champs affichés lors de la CRÉATION d'un utilisateur
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Informations lycée', {
            'fields': ('first_name', 'last_name', 'email', 'role', 'telephone'),
        }),
    )

    def role_badge(self, obj):
        """Affiche le rôle avec une couleur selon le type"""
        colors = {
            'admin':      '#dc3545',  # Rouge
            'censeur':    '#fd7e14',  # Orange
            'enseignant': '#0d6efd',  # Bleu
            'parent':     '#198754',  # Vert
            'eleve':      '#6c757d',  # Gris
        }
        color = colors.get(obj.role, '#6c757d')
        return format_html(
            '<span style="background:{};color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">{}</span>',
            color,
            obj.get_role_display()
        )
    role_badge.short_description = 'Rôle'
    # ↑ short_description = nom de la colonne dans l'admin


# ============================================================
#  ADMIN : ANNÉE SCOLAIRE
# ============================================================
@admin.register(AnneeScolaire)
class AnneeScolaireAdmin(admin.ModelAdmin):

    list_display = ('libelle', 'date_debut', 'date_fin', 'statut_badge', 'created_at')
    list_filter  = ('active',)
    search_fields = ('libelle',)

    # Champs en lecture seule (remplis automatiquement)
    readonly_fields = ('created_at', 'updated_at')

    def statut_badge(self, obj):
        if obj.active:
            return mark_safe(
                '<span style="background:#198754;color:white;padding:2px 8px;'
                'border-radius:4px;font-size:11px">✓ En cours</span>'
            )
        return mark_safe(
            '<span style="background:#6c757d;color:white;padding:2px 8px;'
            'border-radius:4px;font-size:11px">Terminée</span>'
        )
    statut_badge.short_description = 'Statut'

    # Action personnalisée : activer une année depuis la liste
    actions = ['activer_annee']

    def activer_annee(self, request, queryset):
        """Action pour activer une année scolaire depuis la liste admin"""
        if queryset.count() != 1:
            self.message_user(request, "Sélectionnez une seule année.", level='error')
            return
        annee = queryset.first()
        annee.active = True
        annee.save()  # Le save() désactive automatiquement les autres
        self.message_user(request, f"L'année {annee.libelle} est maintenant active.")
    activer_annee.short_description = "Activer cette année scolaire"


# ============================================================
#  ADMIN : LYCÉE
# ============================================================
@admin.register(Lycee)
class LyceeAdmin(admin.ModelAdmin):

    list_display = ('nom', 'acronyme', 'telephone', 'email')

    fieldsets = (
        ('Identité', {
            'fields': ('nom', 'acronyme', 'devise', 'logo')
        }),
        ('Contact', {
            'fields': ('adresse', 'telephone', 'email')
        }),
        ('Administration', {
            'fields': ('ministere',)
        }),
    )


# ============================================================
#  PERSONNALISATION DU SITE D'ADMIN
# ============================================================
admin.site.site_header  = "Gestionnaire de Lycée"
admin.site.site_title   = "Administration"
admin.site.index_title  = "Tableau de bord administrateur"
