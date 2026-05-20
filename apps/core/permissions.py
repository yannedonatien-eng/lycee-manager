# ============================================================
#  apps/core/permissions.py
#  Classes de permissions réutilisables dans toutes les vues
#
#  COMMENT ÇA MARCHE ?
#  ───────────────────
#  Dans Django, une vue peut hériter de "Mixin" pour ajouter
#  des comportements. Nos Mixins vérifient que l'utilisateur
#  a le bon rôle avant d'accéder à une page.
#
#  UTILISATION dans une vue :
#
#    class ListeElevesView(AdminRequiredMixin, ListView):
#        model = Eleve
#        # ↑ Si l'utilisateur n'est pas admin → redirigé vers /login/
#
#  ORDRE important : le Mixin doit être AVANT la vue Django
#    ✓  class MaVue(AdminRequiredMixin, ListView)
#    ✗  class MaVue(ListView, AdminRequiredMixin)
# ============================================================

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


# ============================================================
#  MIXIN DE BASE
# ============================================================
class LyceeLoginRequiredMixin(LoginRequiredMixin):
    """
    Redirige vers la page de connexion si l'utilisateur
    n'est pas connecté.
    
    LoginRequiredMixin fait déjà ça, on surcharge juste
    l'URL de redirection.
    """
    login_url = '/login/'
    redirect_field_name = 'next'
    # ↑ Après connexion, redirige vers la page demandée initialement


# ============================================================
#  MIXINS PAR RÔLE
# ============================================================

class AdminRequiredMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    """
    Accès réservé aux ADMINISTRATEURS uniquement.
    Utilisé pour : gestion des utilisateurs, configuration du lycée...
    """
    def test_func(self):
        # test_func doit retourner True pour autoriser l'accès
        return self.request.user.role == 'admin'

    def handle_no_permission(self):
        # Si le test échoue : afficher une page d'erreur 403
        raise PermissionDenied("Accès réservé aux administrateurs.")


class AdminOuCenseurMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    """
    Accès réservé aux admins ET censeurs/DAF.
    Utilisé pour : gestion financière, paie, statistiques...
    """
    def test_func(self):
        return self.request.user.role in ('admin', 'censeur')

    def handle_no_permission(self):
        raise PermissionDenied("Accès réservé à la direction et à l'administration.")


class EnseignantOuPlusMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    """
    Accès pour les enseignants, censeurs et admins.
    Utilisé pour : saisie des notes, gestion des présences...
    """
    def test_func(self):
        return self.request.user.role in ('admin', 'censeur', 'enseignant')

    def handle_no_permission(self):
        raise PermissionDenied("Accès réservé au personnel de l'établissement.")


class ParentOuEleveMixin(LyceeLoginRequiredMixin, UserPassesTestMixin):
    """
    Accès pour les parents et les élèves (portail).
    Utilisé pour : consultation des notes, bulletins, absences...
    """
    def test_func(self):
        return self.request.user.role in ('parent', 'eleve')

    def handle_no_permission(self):
        raise PermissionDenied("Accès réservé aux parents et élèves.")


class ToutLeMondeMixin(LyceeLoginRequiredMixin):
    """
    Accès pour tout utilisateur connecté, quel que soit son rôle.
    Utilisé pour : profil, messagerie, tableau de bord général...
    """
    # LoginRequiredMixin suffit : juste vérifier que l'utilisateur est connecté
    pass


# ============================================================
#  DÉCORATEURS POUR LES VUES FONCTIONNELLES (optionnel)
# ============================================================
#
#  Si vous préférez écrire des vues en fonctions plutôt qu'en classes :
#
#    @role_required('admin', 'censeur')
#    def ma_vue(request):
#        ...
#
from functools import wraps

def role_required(*roles):
    """
    Décorateur pour les vues fonctionnelles.
    
    Utilisation :
        @role_required('admin')
        def ma_vue(request):
            ...
        
        @role_required('admin', 'censeur', 'enseignant')
        def autre_vue(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # L'utilisateur doit être connecté
            if not request.user.is_authenticated:
                return redirect(f'/login/?next={request.path}')
            # L'utilisateur doit avoir le bon rôle
            if request.user.role not in roles:
                raise PermissionDenied(
                    f"Accès réservé aux rôles : {', '.join(roles)}"
                )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
