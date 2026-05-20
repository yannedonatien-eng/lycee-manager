# ============================================================
#  config/wsgi_pythonanywhere.py
#
#  Copiez ce contenu dans le fichier WSGI de PythonAnywhere :
#  Web → Code → WSGI configuration file
# ============================================================

import sys
import os

# Chemin vers votre projet sur PythonAnywhere
# Remplacez 'lmwpo' par votre nom d'utilisateur PythonAnywhere
path = '/home/lmwpo/lycee-manager'
if path not in sys.path:
    sys.path.insert(0, path)

# Variables d'environnement
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.pythonanywhere'

# Chargez les variables depuis le fichier .env
env_file = os.path.join(path, '.env')
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, _, value = line.partition('=')
                os.environ.setdefault(key.strip(), value.strip())

# Application WSGI Django
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
