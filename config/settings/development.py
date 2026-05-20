# ============================================================
#  config/settings/development.py
#  Settings pour le DÉVELOPPEMENT local
#  Pour l'utiliser : DJANGO_SETTINGS_MODULE=config.settings.development
# ============================================================

# On importe TOUT ce qui est dans base.py, puis on surcharge ce dont on a besoin
from .base import *

# ------------------------------------------------------------
# MODE DEBUG
# ------------------------------------------------------------
# En mode debug, Django affiche des pages d'erreur détaillées
# avec la trace complète. NE JAMAIS mettre True en production !
DEBUG = True

# En développement, on accepte toutes les origines
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# ------------------------------------------------------------
# BASE DE DONNÉES
# ------------------------------------------------------------
# En développement, on utilise SQLite : c'est un simple fichier,
# pas besoin d'installer PostgreSQL sur votre machine.
# Le fichier db.sqlite3 sera créé automatiquement à la racine du projet.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        # ↑ BASE_DIR / 'db.sqlite3' = chemin absolu vers le fichier
    }
}

# ------------------------------------------------------------
# EMAIL
# ------------------------------------------------------------
# En développement, les emails ne sont PAS envoyés.
# Ils s'affichent dans la console (terminal) pour qu'on puisse les lire.
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# ------------------------------------------------------------
# DJANGO DEBUG TOOLBAR
# ------------------------------------------------------------
# Outil très utile en développement : affiche les requêtes SQL,
# le temps d'exécution, les variables de template, etc.
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
INTERNAL_IPS = ['127.0.0.1']

# ------------------------------------------------------------
# CACHE
# ------------------------------------------------------------
# En développement, pas de cache (chaque requête recharge tout)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
    }
}
