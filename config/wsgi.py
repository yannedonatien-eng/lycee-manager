# ============================================================
#  config/wsgi.py
#  Point d'entrée WSGI pour les serveurs de production
#  (Gunicorn, uWSGI...)
#
#  WSGI = Web Server Gateway Interface
#  C'est le protocole qui fait le lien entre Django et le serveur web.
# ============================================================

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_wsgi_application()
