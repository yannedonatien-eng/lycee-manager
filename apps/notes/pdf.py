# ============================================================
#  apps/notes/pdf.py
#
#  Génération des bulletins de notes en PDF avec WeasyPrint.
#
#  COMMENT FONCTIONNE WEASYPRINT ?
#  ────────────────────────────────
#  1. On prépare un contexte avec les données du bulletin
#  2. Django rend le template HTML (notes/pdf/bulletin.html)
#  3. WeasyPrint convertit ce HTML+CSS en PDF
#  4. On retourne le PDF comme réponse HTTP téléchargeable
#
#  UTILISATION :
#  /notes/bulletins/detail/42/pdf/       → PDF d'un bulletin
#  /notes/bulletins/classe/3/periode/1/pdf/ → PDF de toute la classe
# ============================================================

from django.http import HttpResponse
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View

from .models import Bulletin, LigneBulletin, Periode
from apps.eleves.models import Classe
from apps.core.models import Lycee
from apps.presences.models import LignePresence

import logging
logger = logging.getLogger(__name__)


def get_lycee_context():
    """Récupère les informations du lycée pour l'en-tête du bulletin"""
    lycee = Lycee.objects.first()
    if not lycee:
        # Valeurs par défaut si le lycée n'est pas configuré
        lycee = type('Lycee', (), {
            'nom':        'Lycée Municipal de Ouagadougou',
            'acronyme':   'LMO',
            'adresse':    'Ouagadougou, Burkina Faso',
            'telephone':  '',
            'email':      '',
            'devise':     'Le Savoir pour l\'Avenir',
            'ministere':  'Ministère de l\'Éducation Nationale',
            'logo':       None,
        })()
    return lycee


def get_absences_eleve(eleve, periode):
    """Compte les absences et retards d'un élève pour une période"""
    try:
        lignes = LignePresence.objects.filter(
            eleve=eleve,
            feuille__date__gte=periode.date_debut,
            feuille__date__lte=periode.date_fin,
        )
        return {
            'nb_absences': lignes.filter(statut__in=['absent', 'absent_justifie']).count(),
            'nb_retards':  lignes.filter(statut='retard').count(),
        }
    except Exception:
        return {'nb_absences': None, 'nb_retards': None}


def enrichir_bulletin(bulletin):
    """
    Ajoute des données calculées au bulletin pour l'affichage PDF.
    Retourne le bulletin enrichi avec des attributs supplémentaires.
    """
    lignes = bulletin.lignes.select_related('matiere').order_by(
        'matiere__nom'
    )

    # Compte les matières avec moyenne >= 10
    nb_reussies = sum(
        1 for l in lignes if l.moyenne and l.moyenne >= 10
    )

    # Ajoute les données de présence
    absences = get_absences_eleve(bulletin.eleve, bulletin.periode)

    # Attache les données supplémentaires comme attributs
    bulletin.lignes_triees      = lignes
    bulletin.nb_matieres_reussies = nb_reussies
    bulletin.nb_absences        = absences['nb_absences']
    bulletin.nb_retards         = absences['nb_retards']

    return bulletin


class BulletinPDFView(LoginRequiredMixin, View):
    """
    Génère le bulletin PDF d'UN seul élève.

    URL : /notes/bulletins/detail/<pk>/pdf/
    """

    def get(self, request, pk):
        bulletin = get_object_or_404(
            Bulletin.objects.select_related(
                'eleve', 'classe__niveau', 'periode__annee_scolaire'
            ).prefetch_related('lignes__matiere'),
            pk=pk
        )

        return self._generer_pdf(
            request=request,
            bulletins=[bulletin],
            filename=f"bulletin_{bulletin.eleve.matricule}_{bulletin.periode.numero}T.pdf"
        )

    def _generer_pdf(self, request, bulletins, filename):
        lycee = get_lycee_context()

        # Enrichit chaque bulletin avec les données supplémentaires
        bulletins_enrichis = [enrichir_bulletin(b) for b in bulletins]

        context = {
            'bulletins':        bulletins_enrichis,
            'lycee':            lycee,
            'date_generation':  timezone.now().strftime('%d/%m/%Y à %H:%M'),
            'nom_directeur':    'Le Directeur',
            'cachet':           None,
            'signature_directeur': None,
        }

        # Rendu du template HTML
        html_string = render_to_string(
            'notes/pdf/bulletin.html',
            context,
            request=request
        )

        # Génération du PDF avec WeasyPrint
        try:
            import weasyprint
            pdf = weasyprint.HTML(
                string=html_string,
                base_url=request.build_absolute_uri('/')
            ).write_pdf()

            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        except ImportError:
            logger.error("WeasyPrint n'est pas installé.")
            return HttpResponse(
                "WeasyPrint n'est pas installé. Exécutez : pip install weasyprint",
                status=500
            )
        except Exception as e:
            logger.error(f"Erreur génération PDF : {e}")
            return HttpResponse(
                f"Erreur lors de la génération du PDF : {str(e)}",
                status=500
            )


class ClasseBulletinsPDFView(LoginRequiredMixin, View):
    """
    Génère les bulletins PDF de TOUTE une classe en un seul fichier.
    Idéal pour imprimer d'un coup.

    URL : /notes/bulletins/classe/<classe_pk>/periode/<periode_pk>/pdf/
    """

    def get(self, request, classe_pk, periode_pk):
        classe  = get_object_or_404(Classe,  pk=classe_pk)
        periode = get_object_or_404(Periode, pk=periode_pk)

        bulletins = Bulletin.objects.filter(
            classe=classe,
            periode=periode,
        ).select_related(
            'eleve', 'classe__niveau', 'periode__annee_scolaire'
        ).prefetch_related(
            'lignes__matiere'
        ).order_by('rang', 'eleve__nom')

        if not bulletins.exists():
            return HttpResponse(
                f"Aucun bulletin généré pour {classe} — {periode}. "
                "Générez d'abord les bulletins.",
                status=404
            )

        filename = (
            f"bulletins_{classe.nom_complet.replace(' ', '_')}"
            f"_{periode.numero}T.pdf"
        )

        view = BulletinPDFView()
        return view._generer_pdf(
            request=request,
            bulletins=list(bulletins),
            filename=filename
        )
