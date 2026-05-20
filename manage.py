#!/usr/bin/env python
# ============================================================
#  manage.py
#  Outil en ligne de commande de Django
#
#  Exemples d'utilisation :
#    python manage.py runserver         → lancer le serveur
#    python manage.py migrate           → appliquer les migrations
#    python manage.py makemigrations    → créer les fichiers de migration
#    python manage.py createsuperuser   → créer un administrateur
#    python manage.py shell             → console Python interactive
#    python manage.py collectstatic     → rassembler les fichiers statiques
# ============================================================

import os
import sys


def main():
    # On utilise les settings de développement par défaut
    # Pour la production : définir la variable d'env DJANGO_SETTINGS_MODULE
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Impossible d'importer Django. Avez-vous bien activé "
            "votre environnement virtuel et installé Django ?"
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
