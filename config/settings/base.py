# ============================================================
#  config/settings/base.py
#  Settings COMMUNS à tous les environnements (dev et prod)
#  Les settings spécifiques sont dans development.py / production.py
# ============================================================

from pathlib import Path
import environ

# ------------------------------------------------------------
# CHEMINS DE BASE
# ------------------------------------------------------------
# Path(__file__) = chemin de ce fichier : .../config/settings/base.py
# .parent       = .../config/settings/
# .parent       = .../config/
# .parent       = .../lycee_manager/   ← c'est BASE_DIR
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ------------------------------------------------------------
# VARIABLES D'ENVIRONNEMENT (.env)
# ------------------------------------------------------------
# django-environ permet de lire les variables depuis le fichier .env
# au lieu de les écrire directement dans le code (sécurité ++)
env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')  # lit le fichier .env à la racine

# La clé secrète Django : utilisée pour signer les cookies, tokens, etc.
# Elle DOIT rester secrète en production !
SECRET_KEY = env('SECRET_KEY')

# Hôtes autorisés à accéder au site (sécurité en production)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])

# ------------------------------------------------------------
# MODÈLE UTILISATEUR PERSONNALISÉ
# ------------------------------------------------------------
# On dit à Django d'utiliser NOTRE modèle User (dans apps/core/models.py)
# au lieu du modèle User par défaut.
# IMPORTANT : doit être défini AVANT la première migration !
AUTH_USER_MODEL = 'core.User'

# ------------------------------------------------------------
# APPLICATIONS INSTALLÉES
# ------------------------------------------------------------
# On sépare en 3 groupes pour plus de clarté :

# 1. Apps natives Django (toujours nécessaires)
DJANGO_APPS = [
    'django.contrib.admin',        # Interface d'administration
    'django.contrib.auth',         # Système d'authentification
    'django.contrib.contenttypes', # Nécessaire pour les permissions
    'django.contrib.sessions',     # Gestion des sessions utilisateurs
    'django.contrib.messages',     # Système de notifications flash
    'django.contrib.staticfiles',  # Gestion des fichiers CSS/JS/images
]

# 2. Apps tierces (installées via pip)
THIRD_PARTY_APPS = [
    'rest_framework',       # Django REST Framework → API pour portail parents
    'django_celery_beat',   # Planificateur de tâches (paie mensuelle, relances...)
    'corsheaders',          # Autorise les requêtes depuis d'autres domaines (API)
    'crispy_forms',         # Rendu automatique et propre des formulaires
    'crispy_bootstrap5',    # Thème Bootstrap 5 pour crispy_forms
]

# 3. Nos propres applications (les 10 modules + core)
LOCAL_APPS = [
    'apps.core',             # Transversal : auth, rôles, année scolaire
    'apps.eleves',           # Module 01 : élèves & inscriptions
    'apps.emploi_du_temps',  # Module 02 : emploi du temps & salles
    'apps.presences',        # Module 03 : présences & absences
    'apps.notes',            # Module 04 : notes & bulletins
    'apps.personnel',        # Module 05 : gestion du personnel
    'apps.paie',             # Module 06 : paie & salaires
    'apps.scolarite',        # Module 07 : frais de scolarité & paiements
    'apps.communication',    # Module 08 : communication & portail parents
    'apps.bibliotheque',     # Module 09 : bibliothèque & ressources
    'apps.statistiques',     # Module 10 : tableau de bord & statistiques
    'apps.examens',          # Module 11 : examens officiels BEPC / BAC
    'apps.discipline',       # Module 12 : discipline & sanctions
]

# Django lit INSTALLED_APPS comme une seule liste fusionnée
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ------------------------------------------------------------
# MIDDLEWARE
# ------------------------------------------------------------
# Les middlewares sont des "couches" qui interceptent chaque requête HTTP
# avant qu'elle arrive à la vue, et chaque réponse avant qu'elle parte.
# L'ordre est important !
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # ↑ Sécurité HTTPS, en-têtes de sécurité

    'django.contrib.sessions.middleware.SessionMiddleware',
    # ↑ Gère les sessions (panier, utilisateur connecté...)

    'corsheaders.middleware.CorsMiddleware',
    # ↑ Autorise les requêtes CORS (API portail parents)

    'django.middleware.common.CommonMiddleware',
    # ↑ Gestion des URLs (ajoute / en fin d'URL si besoin)

    'django.middleware.csrf.CsrfViewMiddleware',
    # ↑ Protection contre les attaques CSRF (formulaires)

    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # ↑ Attache l'utilisateur connecté à chaque requête (request.user)

    'django.contrib.messages.middleware.MessageMiddleware',
    # ↑ Permet d'envoyer des messages flash (succès, erreur...)

    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # ↑ Empêche l'intégration du site dans une iframe (sécurité)
]

# ------------------------------------------------------------
# URLS
# ------------------------------------------------------------
# Fichier principal de routage des URLs
ROOT_URLCONF = 'config.urls'

# ------------------------------------------------------------
# TEMPLATES (HTML)
# ------------------------------------------------------------
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],  # Dossier templates/ à la racine
        'APP_DIRS': True,  # Cherche aussi dans templates/ de chaque app
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                # ↑ Donne accès à "request" dans tous les templates
                'django.contrib.auth.context_processors.auth',
                # ↑ Donne accès à "user" dans tous les templates
                'django.contrib.messages.context_processors.messages',
                # ↑ Donne accès aux messages flash dans tous les templates
            ],
        },
    },
]

# Fichier WSGI pour déploiement (Gunicorn, uWSGI...)
WSGI_APPLICATION = 'config.wsgi.application'

# ------------------------------------------------------------
# INTERNATIONALISATION
# ------------------------------------------------------------
LANGUAGE_CODE = 'fr-fr'          # Interface en français
TIME_ZONE = 'Africa/Ouagadougou' # Fuseau horaire du Burkina Faso
USE_I18N = True                  # Activer les traductions
USE_TZ = True                    # Utiliser les dates avec timezone

# ------------------------------------------------------------
# FICHIERS STATIQUES (CSS, JS, images du site)
# ------------------------------------------------------------
STATIC_URL = '/static/'                         # URL d'accès dans le navigateur
STATICFILES_DIRS = [BASE_DIR / 'static']        # Où Django cherche les fichiers
STATIC_ROOT = BASE_DIR / 'staticfiles'          # Où "collectstatic" les copie en prod

# ------------------------------------------------------------
# FICHIERS MEDIA (uploads des utilisateurs : photos, PDF...)
# ------------------------------------------------------------
MEDIA_URL = '/media/'               # URL d'accès dans le navigateur
MEDIA_ROOT = BASE_DIR / 'media'     # Dossier physique sur le serveur

# ------------------------------------------------------------
# CLÉ PRIMAIRE PAR DÉFAUT
# ------------------------------------------------------------
# Tous les modèles auront automatiquement un champ "id" de type BigAutoField
# (entier 64 bits, peut aller jusqu'à 9 223 372 036 854 775 807)
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ------------------------------------------------------------
# CELERY (tâches asynchrones et planifiées)
# ------------------------------------------------------------
# Celery est un système qui permet d'exécuter des tâches en arrière-plan.
# Exemples d'utilisation dans notre lycée :
#   - Envoyer un email aux parents quand un élève est absent
#   - Générer automatiquement les bulletins de paie chaque mois
#   - Envoyer des relances pour les frais de scolarité impayés

CELERY_BROKER_URL = env('REDIS_URL', default='redis://localhost:6379/0')
# ↑ Redis est la "file d'attente" où Celery stocke les tâches à faire

CELERY_RESULT_BACKEND = env('REDIS_URL', default='redis://localhost:6379/0')
# ↑ Où Celery stocke les résultats des tâches terminées

CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
# ↑ Planificateur de tâches récurrentes (comme un cron job)

CELERY_TIMEZONE = TIME_ZONE  # Même fuseau horaire que Django

# ------------------------------------------------------------
# DJANGO REST FRAMEWORK (API)
# ------------------------------------------------------------
# Configuration de base de l'API (utilisée par le portail parents)
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        # ↑ L'authentification se fait via la session Django (cookie)
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
        # ↑ Par défaut, toutes les routes API nécessitent d'être connecté
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    # ↑ Les listes de l'API sont paginées par 20 éléments
}

# ------------------------------------------------------------
# CRISPY FORMS (formulaires Bootstrap 5)
# ------------------------------------------------------------
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# ------------------------------------------------------------
# EMAIL
# ------------------------------------------------------------
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@lycee.bf')

# ------------------------------------------------------------
# AUTHENTIFICATION
# ------------------------------------------------------------
# Après connexion réussie → redirige vers le tableau de bord
LOGIN_REDIRECT_URL  = '/accueil/'
# Si non connecté et accès page protégée → redirige vers login
LOGIN_URL           = '/login/'
# Après déconnexion → redirige vers login
LOGOUT_REDIRECT_URL = '/login/'
