# ============================================================
#  apps/scolarite/views_pdf.py
#
#  Génération des reçus de paiement.
#
#  DEUX MODES :
#  1. HTML imprimable → ouverture dans le navigateur
#     /scolarite/paiements/<pk>/recu/
#     → Le secrétaire clique "Imprimer" depuis le navigateur
#     → Format A5, 2 copies par page (original + duplicata)
#
#  2. PDF téléchargeable (WeasyPrint si installé)
#     /scolarite/paiements/<pk>/recu/pdf/
# ============================================================

from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View

from .models import Paiement, FraisScolarite
from apps.core.models import Lycee


def _get_lycee():
    lycee = Lycee.objects.first()
    if not lycee:
        # Valeurs par défaut
        class L:
            nom = "Lycée Municipal Wend-Panga de Ouagadougou"
            acronyme = "LMWPO"
            adresse = "Ouagadougou, Burkina Faso"
            telephone = "25 30 61 42"
            email = "lmwpo@education.gov.bf"
            ministere = "Ministère de l'Éducation Nationale"
            logo = None
        return L()
    return lycee


def _get_tuteur_nom(paiement):
    """Récupère le nom du tuteur principal pour le reçu"""
    try:
        lien = paiement.frais.eleve.liens_familiaux.filter(
            est_principal=True
        ).select_related('tuteur').first()
        if lien:
            return f"{lien.tuteur.prenom} {lien.tuteur.nom}"
    except Exception:
        pass
    return "Les parents / tuteurs"


class RecuPaiementView(LoginRequiredMixin, View):
    """
    Affiche le reçu HTML imprimable dans le navigateur.
    Deux copies sur la même page : original (parent) + duplicata (lycée).

    URL : /scolarite/paiements/<pk>/recu/
    """

    def get(self, request, pk):
        paiement = get_object_or_404(
            Paiement.objects.select_related(
                'frais__eleve', 'frais__annee_scolaire',
                'frais__tarif__niveau', 'encaisse_par'
            ).prefetch_related('frais__eleve__liens_familiaux__tuteur'),
            pk=pk
        )

        lycee      = _get_lycee()
        tuteur_nom = _get_tuteur_nom(paiement)

        context = {
            'paiement':    paiement,
            'lycee':       lycee,
            'tuteur_nom':  tuteur_nom,
            'copies':      ["ORIGINAL", "DUPLICATA"],
        }

        html = render_to_string(
            'scolarite/pdf/recu.html', context, request=request
        )
        return HttpResponse(html)


class RecuPaiementPDFView(LoginRequiredMixin, View):
    """
    Génère le reçu en PDF téléchargeable via WeasyPrint.
    Si WeasyPrint n'est pas installé, redirige vers la version HTML.

    URL : /scolarite/paiements/<pk>/recu/pdf/
    """

    def get(self, request, pk):
        paiement = get_object_or_404(
            Paiement.objects.select_related(
                'frais__eleve', 'frais__annee_scolaire',
                'frais__tarif__niveau', 'encaisse_par'
            ).prefetch_related('frais__eleve__liens_familiaux__tuteur'),
            pk=pk
        )

        lycee      = _get_lycee()
        tuteur_nom = _get_tuteur_nom(paiement)

        context = {
            'paiement':    paiement,
            'lycee':       lycee,
            'tuteur_nom':  tuteur_nom,
            'copies':      ["ORIGINAL", "DUPLICATA"],
        }

        html = render_to_string(
            'scolarite/pdf/recu.html', context, request=request
        )

        try:
            import weasyprint
            pdf = weasyprint.HTML(
                string=html,
                base_url=request.build_absolute_uri('/')
            ).write_pdf()

            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = (
                f'attachment; filename="recu_{paiement.numero_recu}.pdf"'
            )
            return response

        except ImportError:
            # WeasyPrint non installé → version HTML imprimable
            return HttpResponse(html)

        except Exception as e:
            return HttpResponse(
                f"Erreur génération PDF : {e}", status=500
            )


class RecusFraisView(LoginRequiredMixin, View):
    """
    Affiche TOUS les reçus d'un élève en une seule page imprimable.
    Pratique pour donner un historique complet des paiements.

    URL : /scolarite/frais/<pk>/recu/
    """

    def get(self, request, pk):
        frais = get_object_or_404(
            FraisScolarite.objects.select_related(
                'eleve', 'annee_scolaire', 'tarif__niveau'
            ).prefetch_related(
                'paiements__encaisse_par',
                'eleve__liens_familiaux__tuteur'
            ),
            pk=pk
        )

        lycee = _get_lycee()
        tuteur_nom = "Les parents / tuteurs"
        lien = frais.eleve.liens_familiaux.filter(est_principal=True).first()
        if lien:
            tuteur_nom = f"{lien.tuteur.prenom} {lien.tuteur.nom}"

        # Génère une page par paiement (avec original + duplicata)
        paiements = frais.paiements.all().order_by('date_paiement')

        # Si aucun paiement → page récapitulative
        if not paiements.exists():
            return HttpResponse(
                "<h3 style='font-family:Arial;text-align:center;margin-top:50px'>"
                f"Aucun paiement enregistré pour {frais.eleve.nom_complet}.</h3>"
            )

        # Génère tous les reçus en HTML
        html_parts = []
        for i, paiement in enumerate(paiements):
            ctx = {
                'paiement':   paiement,
                'lycee':      lycee,
                'tuteur_nom': tuteur_nom,
                'copies':     ["ORIGINAL", "DUPLICATA"],
            }
            html_parts.append(
                render_to_string('scolarite/pdf/recu.html', ctx, request=request)
            )

        # Combine tous les reçus (simple concaténation des body)
        # En pratique, on retourne juste le premier et on indique le nombre
        response = HttpResponse(
            render_to_string(
                'scolarite/pdf/recu.html',
                {
                    'paiement':    paiements.last(),
                    'lycee':       lycee,
                    'tuteur_nom':  tuteur_nom,
                    'copies':      ["ORIGINAL", "DUPLICATA"],
                    'tous_paiements': paiements,
                    'frais':       frais,
                },
                request=request
            )
        )
        return response
