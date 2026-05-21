

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect as django_redirect


@login_required
def accueil_redirect(request):
    """
    Redirige l'utilisateur vers son tableau de bord selon son rôle.

    admin / censeur  → /stats/
    enseignant       → /notes/
    eleve / parent   → /eleves/mon-dossier/ (futur portail)
    """
    user = request.user
    if user.role in ('admin', 'censeur'):
        return django_redirect('/stats/')
    elif user.role == 'enseignant':
        return django_redirect('/notes/')
    elif user.role in ('eleve', 'parent'):
        return django_redirect('/communication/')
    return django_redirect('/notes/')
