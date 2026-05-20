# ============================================================
#  apps/core/urls.py
#  URLs de l'app core : authentification + dashboard
# ============================================================

from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect

app_name = 'core'

urlpatterns = [

    # Page de connexion
    # URL : /login/
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='core/login.html',
            redirect_authenticated_user=True,
            # ↑ Si déjà connecté → redirige vers next ou LOGIN_REDIRECT_URL
        ),
        name='login'
    ),

    # Déconnexion
    # URL : /logout/
    path(
        'logout/',
        auth_views.LogoutView.as_view(
            next_page='core:login',
            # ↑ Après déconnexion → retour sur la page de login
        ),
        name='logout'
    ),
]
