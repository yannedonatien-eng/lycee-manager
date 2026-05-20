#!/bin/bash
# ============================================================
#  deploy_pythonanywhere.sh
#
#  Script de déploiement pour PythonAnywhere.
#  Lancez-le depuis la console Bash de PythonAnywhere :
#  bash deploy_pythonanywhere.sh
# ============================================================

set -e  # Arrête si une commande échoue

USERNAME="lmwpo"   # ← Changez par votre username PythonAnywhere
PROJECT="lycee-manager"
HOME_DIR="/home/$USERNAME"
PROJECT_DIR="$HOME_DIR/$PROJECT"
VENV_DIR="$HOME_DIR/venv_lycee"
GITHUB_URL="https://github.com/yannedonatien-eng/lycee-manager.git"

echo ""
echo "=================================================="
echo "  DÉPLOIEMENT LYCÉE MANAGER — PythonAnywhere"
echo "=================================================="

# ── Étape 1 : Cloner ou mettre à jour le dépôt ─────────────
echo ""
echo "→ Étape 1 : Récupération du code depuis GitHub..."
if [ -d "$PROJECT_DIR" ]; then
    echo "  Mise à jour du projet existant..."
    cd "$PROJECT_DIR"
    git pull origin main
else
    echo "  Clonage du dépôt..."
    cd "$HOME_DIR"
    git clone "$GITHUB_URL" "$PROJECT"
    cd "$PROJECT_DIR"
fi
echo "  ✓ Code récupéré"

# ── Étape 2 : Environnement virtuel ────────────────────────
echo ""
echo "→ Étape 2 : Environnement virtuel Python..."
if [ ! -d "$VENV_DIR" ]; then
    python3.11 -m venv "$VENV_DIR"
    echo "  ✓ Virtualenv créé"
else
    echo "  ✓ Virtualenv existant"
fi

source "$VENV_DIR/bin/activate"

# ── Étape 3 : Installation des dépendances ─────────────────
echo ""
echo "→ Étape 3 : Installation des dépendances..."
pip install --upgrade pip --quiet
pip install -r "$PROJECT_DIR/requirements.txt" --quiet
pip install mysqlclient --quiet   # MySQL pour PythonAnywhere
echo "  ✓ Dépendances installées"

# ── Étape 4 : Variables d'environnement ────────────────────
echo ""
echo "→ Étape 4 : Vérification des variables d'environnement..."
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "  ⚠ Fichier .env manquant !"
    echo "  Créez-le depuis .env.pythonanywhere :"
    echo "  cp $PROJECT_DIR/.env.pythonanywhere $PROJECT_DIR/.env"
    echo "  nano $PROJECT_DIR/.env"
    echo ""
    read -p "  Appuyez sur Entrée après avoir créé le .env..." dummy
fi

# Charge les variables d'environnement
export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs)

# ── Étape 5 : Migrations ───────────────────────────────────
echo ""
echo "→ Étape 5 : Migrations de la base de données..."
cd "$PROJECT_DIR"
python manage.py migrate --settings=config.settings.pythonanywhere
echo "  ✓ Migrations appliquées"

# ── Étape 6 : Fichiers statiques ───────────────────────────
echo ""
echo "→ Étape 6 : Collecte des fichiers statiques..."
python manage.py collectstatic --noinput --settings=config.settings.pythonanywhere
echo "  ✓ Statiques collectés"

# ── Étape 7 : Création du superadmin (si nécessaire) ───────
echo ""
echo "→ Étape 7 : Superadmin..."
python manage.py shell --settings=config.settings.pythonanywhere << 'PYTHON'
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        username='admin',
        email='admin@lycee.bf',
        password='AdminLycee2024!',
        first_name='Administrateur',
        last_name='LMWPO',
    )
    print("  ✓ Superadmin créé : admin / AdminLycee2024!")
else:
    print("  ✓ Superadmin déjà existant")
PYTHON

# ── Résumé ─────────────────────────────────────────────────
echo ""
echo "=================================================="
echo "  ✅ DÉPLOIEMENT TERMINÉ !"
echo "=================================================="
echo ""
echo "  PROCHAINES ÉTAPES MANUELLES :"
echo ""
echo "  1. Dans PythonAnywhere → Web → Add a new web app"
echo "     Framework : Manual configuration"
echo "     Python version : 3.11"
echo ""
echo "  2. Virtualenv path :"
echo "     $VENV_DIR"
echo ""
echo "  3. WSGI file → coller le contenu de :"
echo "     $PROJECT_DIR/config/wsgi_pythonanywhere.py"
echo ""
echo "  4. Static files :"
echo "     URL: /static/  → Directory: $PROJECT_DIR/staticfiles"
echo "     URL: /media/   → Directory: $PROJECT_DIR/media"
echo ""
echo "  5. Cliquez Reload pour lancer l'application"
echo ""
echo "  URL : https://$USERNAME.pythonanywhere.com"
echo ""
