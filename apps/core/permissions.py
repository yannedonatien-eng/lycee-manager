# ============================================================
#  apps/core/permissions.py
#
#  Permissions par rôle pour le Gestionnaire de Lycée.
#
#  RÔLES DISPONIBLES :
#  ─────────────────────────────────────────────────────────
#  admin      → Proviseur / Direction : accès total
#  censeur    → Censeur / DAF / Intendant : gestion administrative
#  enseignant → Enseignant : ses classes, ses notes, ses présences
#  eleve      → Élève : ses notes, son bulletin, ses absences
#  parent     → Parent : même accès que élève
#
#  HIÉRARCHIE DES MIXINS :
#  ─────────────────────────────────────────────────────────
#  AdminRequiredMixin        → admin seulement
#  AdminOuCenseurMixin       → admin + censeur
#  EnseignantOuPlusMixin     → admin + censeur + enseignant
#  ToutLeMondeMixin          → tout le monde connecté
#  EleveMixin                → élève / parent seulement
# ============================================================

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from functools import wraps


# ── Rôles du personnel (ont accès aux fonctions de gestion) ─
ROLES_PERSONNEL  = ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant')

# ── Rôles direction (ont accès aux fonctions sensibles) ─────
ROLES_DIRECTION  = ('admin', 'directrice', 'censeur', 'secretaire')
ROLES_PAIEMENT   = ('admin', 'censeur', 'secretaire')  # directrice exclue des paiements

# ── Tous les rôles ──────────────────────────────────────────
TOUS_ROLES       = ('admin', 'directrice', 'censeur', 'secretaire', 'enseignant', 'eleve', 'parent')


# ============================================================
#  MIXIN DE BASE
# ============================================================
class LyceeLoginRequiredMixin(LoginRequiredMixin):
    """Redirige vers /login/ si non connecté."""
    login_url = '/login/'
    redirect_field_name = 'next'


# ============================================================
#  ADMIN SEULEMENT
#  Utilisé pour : configuration système, gestion utilisateurs
# ============================================================
class AdminRequiredMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role == 'admin'

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect(f'/login/?next={self.request.path}')
        raise PermissionDenied("Accès réservé à l'administration.")


# ============================================================
#  ADMIN + CENSEUR
#  Utilisé pour : paie, scolarité, SMS, examens, discipline,
#                 statistiques, personnel
# ============================================================
class AdminOuCenseurMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role in ROLES_DIRECTION

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect(f'/login/?next={self.request.path}')
        raise PermissionDenied("Accès réservé à la direction et à l'administration.")


# ============================================================
#  ADMIN + CENSEUR + ENSEIGNANT
#  Utilisé pour : notes, présences, emploi du temps,
#                 bibliothèque, communication (partielle)
# ============================================================
class EnseignantOuPlusMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role in ROLES_PERSONNEL

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect(f'/login/?next={self.request.path}')
        raise PermissionDenied("Accès réservé au personnel de l'établissement.")


# ============================================================
#  TOUT LE MONDE CONNECTÉ
#  Utilisé pour : tableau de bord (limité), profil,
#                 annonces, messagerie
# ============================================================
class ToutLeMondeMixin(LyceeLoginRequiredMixin):
    """Tout utilisateur connecté, quel que soit son rôle."""
    pass


# ============================================================
#  ÉLÈVE / PARENT SEULEMENT
#  Utilisé pour : portail élève (ses notes, son bulletin,
#                 ses absences, ses frais)
# ============================================================
class EleveMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role in ('eleve', 'parent', 'admin', 'censeur')

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect(f'/login/?next={self.request.path}')
        raise PermissionDenied("Accès non autorisé.")


# ============================================================
#  PROPRIÉTÉ : est-ce que l'utilisateur peut gérer X ?
#  Utilisé dans les templates avec {{ request.user.peut_xxx }}
# ============================================================
#
#  Ces propriétés sont définies dans le modèle User (core/models.py).
#  Ici on les documente pour référence :
#
#  user.peut_gerer_eleves    → admin, censeur
#  user.peut_saisir_notes    → admin, censeur, enseignant
#  user.peut_gerer_paie      → admin, censeur
#  user.peut_voir_stats      → admin, censeur
#  user.est_enseignant       → enseignant
#  user.est_eleve            → eleve
#
# ============================================================


# ============================================================
#  DÉCORATEUR POUR VUES FONCTIONNELLES
# ============================================================
def role_required(*roles):
    """
    Décorateur pour les vues fonctionnelles.

    Usage :
        @role_required('admin', 'censeur')
        def ma_vue(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f'/login/?next={request.path}')
            if request.user.role not in roles:
                raise PermissionDenied(
                    f"Accès réservé aux rôles : {', '.join(roles)}"
                )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
