# ============================================================
#  apps/emploi_du_temps/templatetags/edt_tags.py
#
#  Filtres Django personnalisés pour les templates de l'EDT.
#
#  QU'EST-CE QU'UN TEMPLATETAG ?
#  ──────────────────────────────
#  Django propose des filtres intégrés (|date, |pluralize...).
#  On peut créer ses propres filtres pour des besoins spécifiques.
#
#  UTILISATION dans un template :
#    {% load edt_tags %}
#    {{ mon_dictionnaire|get_item:ma_cle }}
#    → équivalent à mon_dictionnaire[ma_cle] en Python
#
#  Le problème : dans les templates Django, on ne peut pas
#  écrire dict[variable] directement avec une variable comme clé.
#  Ce filtre résout ça.
# ============================================================

from django import template

register = template.Library()
# ↑ register est obligatoire — c'est l'objet qui enregistre nos filtres


@register.filter
def get_item(dictionary, key):
    """
    Filtre pour accéder à un dictionnaire avec une clé variable.

    UTILISATION :
        {{ grille|get_item:num_jour }}
        → retourne grille[num_jour]

    Sans ce filtre, les templates Django ne permettent pas
    d'accéder à dict[variable] (seulement dict.cle_statique).
    """
    try:
        # On convertit la clé en entier si possible
        # (les jours sont stockés comme entiers : 1=Lundi, 2=Mardi...)
        return dictionary.get(int(key))
    except (ValueError, TypeError, AttributeError):
        return dictionary.get(key)


@register.filter
def multiply(value, arg):
    """
    Multiplie deux valeurs.
    Utile pour calculer des largeurs/hauteurs en CSS.

    UTILISATION :
        {{ coefficient|multiply:10 }}px
    """
    try:
        return int(value) * int(arg)
    except (ValueError, TypeError):
        return 0
