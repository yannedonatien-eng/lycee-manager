# ============================================================
#  apps/emploi_du_temps/admin.py
# ============================================================

from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import Matiere, Salle, CreneauHoraire, Creneau


@admin.register(Matiere)
class MatiereAdmin(admin.ModelAdmin):
    list_display  = ('couleur_apercu', 'nom', 'code', 'coefficient', 'est_principale')
    search_fields = ('nom', 'code')
    list_filter   = ('est_principale',)

    def couleur_apercu(self, obj):
        """Affiche un carré de la couleur de la matière"""
        return format_html(
            '<div style="width:20px;height:20px;border-radius:4px;background:{};'
            'display:inline-block;border:1px solid #ccc"></div>',
            obj.couleur
        )
    couleur_apercu.short_description = ''


@admin.register(Salle)
class SalleAdmin(admin.ModelAdmin):
    list_display  = ('nom', 'type_salle', 'capacite', 'est_disponible')
    list_filter   = ('type_salle', 'est_disponible')
    search_fields = ('nom',)


@admin.register(CreneauHoraire)
class CreneauHoraireAdmin(admin.ModelAdmin):
    list_display = ('nom', 'heure_debut', 'heure_fin', 'duree_minutes', 'ordre')
    ordering     = ['ordre']

    def duree_minutes(self, obj):
        return f"{obj.duree_minutes} min"
    duree_minutes.short_description = 'Durée'


@admin.register(Creneau)
class CreneauAdmin(admin.ModelAdmin):
    list_display  = (
        'get_jour_display', 'creneau_horaire', 'matiere',
        'classe', 'enseignant', 'salle', 'est_actif'
    )
    list_filter   = ('jour', 'annee_scolaire', 'matiere', 'est_actif')
    search_fields = (
        'classe__niveau__nom', 'matiere__nom',
        'enseignant__user__last_name'
    )
    raw_id_fields = ('enseignant', 'classe')

    def get_jour_display(self, obj):
        return obj.get_jour_display()
    get_jour_display.short_description = 'Jour'
