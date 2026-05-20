# ============================================================
#  config/settings/pythonanywhere.py
#
#  Settings spécifiques à PythonAnywhere.
#  Activé via : DJANGO_SETTINGS_MODULE=config.settings.pythonanywhere
# ============================================================

from .base import *
import os

# ── Sécurité ────────────────────────────────────────────────
DEBUG       = False
SECRET_KEY  = os.environ.get('SECRET_KEY', '')
ALLOWED_HOSTS = [
    'lmwpo.pythonanywhere.com',       # ← remplacez par votre nom d'utilisateur
    'www.lmwpo.pythonanywhere.com',
    'localhost',
    '127.0.0.1',
]

# ── Base de données MySQL (fournie par PythonAnywhere) ──────
# PythonAnywhere fournit MySQL gratuitement
# Récupérez les infos dans l'onglet "Databases" de votre dashboard
DATABASES = {
    'default': {
        'ENGINE':   'django.db.backends.mysql',
        'NAME':     os.environ.get('DB_NAME',     'lmwpo$lycee_db'),
        'USER':     os.environ.get('DB_USER',     'lmwpo'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST':     os.environ.get('DB_HOST',     'lmwpo.mysql.pythonanywhere-services.com'),
        'OPTIONS':  {'charset': 'utf8mb4'},
    }
}

# ── Fichiers statiques ───────────────────────────────────────
STATIC_URL  = '/static/'
STATIC_ROOT = '/home/lmwpo/lycee-manager/staticfiles'  # ← adaptez votre username

MEDIA_URL   = '/media/'
MEDIA_ROOT  = '/home/lmwpo/lycee-manager/media'        # ← adaptez votre username

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

# ── Email ────────────────────────────────────────────────────
EMAIL_BACKEND       = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST          = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT          = 587
EMAIL_USE_TLS       = True
EMAIL_HOST_USER     = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL  = 'noreply@lycee.bf'

# ── Sécurité HTTPS ───────────────────────────────────────────
SECURE_PROXY_SSL_HEADER        = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE          = True
CSRF_COOKIE_SECURE             = True
SECURE_HSTS_SECONDS            = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# ── SMS & Coris Money ────────────────────────────────────────
SMS_PROVIDER         = os.environ.get('SMS_PROVIDER', 'console')
SMS_API_KEY          = os.environ.get('SMS_API_KEY', '')
SMS_SENDER_ID        = os.environ.get('SMS_SENDER_ID', 'LYCEE_WPO')
WHATSAPP_TOKEN       = os.environ.get('WHATSAPP_TOKEN', '')
WHATSAPP_PHONE_ID    = os.environ.get('WHATSAPP_PHONE_ID', '')
CORIS_ENV            = os.environ.get('CORIS_ENV', 'sandbox')
CORIS_MERCHANT_ID    = os.environ.get('CORIS_MERCHANT_ID', '')
CORIS_API_KEY        = os.environ.get('CORIS_API_KEY', '')
CORIS_API_SECRET     = os.environ.get('CORIS_API_SECRET', '')
CORIS_WEBHOOK_SECRET = os.environ.get('CORIS_WEBHOOK_SECRET', '')
BASE_URL             = 'https://lmwpo.pythonanywhere.com'

# ── Logs ─────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}

# ── Désactive debug toolbar en production ────────────────────
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'debug_toolbar']
MIDDLEWARE     = [m for m in MIDDLEWARE if 'debug_toolbar' not in m]
