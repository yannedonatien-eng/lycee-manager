# ============================================================
#  apps/statistiques/views.py
# ============================================================

from django.views.generic import View
from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.utils import timezone

from .queries import (
    get_stats_generales, get_stats_presences,
    get_resultats_par_classe, get_masse_salariale_par_mois,
    get_top_absenteisme, get_recouvrement_par_niveau
)
from apps.core.permissions import AdminOuCenseurMixin, EnseignantOuPlusMixin
from apps.core.models import AnneeScolaire
from apps.notes.models import Periode


# ============================================================
#  VUE 1 : Tableau de bord principal (KPIs)
# ============================================================
class TableauDeBordView(EnseignantOuPlusMixin, View):
    """
    Page principale des statistiques avec tous les KPIs.
    Les graphiques sont rendus côté client avec Chart.js
    en appelant les endpoints JSON définis ci-dessous.
    """
    template_name = 'statistiques/dashboard.html'

    def get(self, request):
        annee = AnneeScolaire.get_active()
        if not annee:
            return render(request, self.template_name, {
                'titre_page': 'Tableau de bord',
                'annee': None,
            })

        stats       = get_stats_generales(annee)
        presences   = get_stats_presences(annee)
        absenteisme = get_top_absenteisme(annee)

        return render(request, self.template_name, {
            'stats':        stats,
            'presences':    presences,
            'absenteisme':  absenteisme,
            'annee':        annee,
            'titre_page':   'Tableau de bord',
        })


# ============================================================
#  VUE 2 : API JSON — Résultats par classe (pour Chart.js)
# ============================================================
class ResultatsParClasseAPIView(EnseignantOuPlusMixin, View):
    """
    Endpoint JSON consommé par Chart.js dans le template.

    URL : /stats/api/resultats/?periode=1
    Réponse :
    {
        "labels": ["Terminale D", "Terminale A", ...],
        "moyennes": [12.5, 11.8, ...]
    }
    """

    def get(self, request):
        annee      = AnneeScolaire.get_active()
        periode_pk = request.GET.get('periode')
        periode    = None

        if periode_pk:
            try:
                periode = Periode.objects.get(pk=periode_pk)
            except Periode.DoesNotExist:
                pass

        data = get_resultats_par_classe(annee, periode)

        return JsonResponse({
            'labels':   [d['classe'] for d in data],
            'moyennes': [d['moyenne'] for d in data],
            'effectifs': [d['nb_eleves'] for d in data],
        })


# ============================================================
#  VUE 3 : API JSON — Masse salariale (pour Chart.js)
# ============================================================
class MasseSalarialeAPIView(AdminOuCenseurMixin, View):
    """
    URL : /stats/api/salaires/?annee=2024
    """

    def get(self, request):
        annee = int(request.GET.get('annee', timezone.now().year))
        data  = get_masse_salariale_par_mois(annee)

        return JsonResponse({
            'labels': [d['label'] for d in data],
            'totaux': [d['total'] for d in data],
        })


# ============================================================
#  VUE 4 : API JSON — Recouvrement scolarité
# ============================================================
class RecouvrementAPIView(AdminOuCenseurMixin, View):
    """
    URL : /stats/api/recouvrement/
    """

    def get(self, request):
        annee = AnneeScolaire.get_active()
        data  = get_recouvrement_par_niveau(annee)

        return JsonResponse({
            'labels': [d['niveau'] for d in data],
            'dus':    [d['du']    for d in data],
            'payes':  [d['paye']  for d in data],
            'taux':   [d['taux']  for d in data],
        })


# ============================================================
#  VUE 5 : Export Excel
# ============================================================
class ExportExcelView(AdminOuCenseurMixin, View):
    """
    Génère un fichier Excel avec les statistiques principales.
    Utilise openpyxl (déjà dans les requirements).
    """

    def get(self, request, type_export):
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        annee = AnneeScolaire.get_active()
        wb    = openpyxl.Workbook()

        if type_export == 'scolarite':
            self._export_scolarite(wb, annee)
            filename = f'scolarite_{annee}.xlsx'

        elif type_export == 'presences':
            self._export_presences(wb, annee)
            filename = f'presences_{annee}.xlsx'

        elif type_export == 'resultats':
            self._export_resultats(wb, annee)
            filename = f'resultats_{annee}.xlsx'

        else:
            return HttpResponse("Type d'export inconnu.", status=400)

        # Retourne le fichier Excel en réponse HTTP
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response

    def _export_scolarite(self, wb, annee):
        """Onglet : Frais de scolarité"""
        from apps.scolarite.models import FraisScolarite
        ws = wb.active
        ws.title = 'Scolarité'

        # En-têtes
        headers = ['Matricule', 'Nom', 'Prénom', 'Classe', 'Montant dû',
                   'Montant payé', 'Solde restant', 'Statut']
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(fill_type='solid', fgColor='2C3E50')

        # Données
        frais = FraisScolarite.objects.filter(
            annee_scolaire=annee
        ).select_related('eleve').order_by('eleve__nom')

        for row, f in enumerate(frais, 2):
            classe = f.eleve.classe_actuelle
            ws.cell(row=row, column=1, value=f.eleve.matricule)
            ws.cell(row=row, column=2, value=f.eleve.nom)
            ws.cell(row=row, column=3, value=f.eleve.prenom)
            ws.cell(row=row, column=4, value=str(classe) if classe else '—')
            ws.cell(row=row, column=5, value=int(f.montant_du))
            ws.cell(row=row, column=6, value=int(f.montant_paye))
            ws.cell(row=row, column=7, value=int(f.solde_restant))
            ws.cell(row=row, column=8, value=f.get_statut_display())

        # Ajuste la largeur des colonnes
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_len + 4

    def _export_presences(self, wb, annee):
        """Onglet : Statistiques de présence"""
        from apps.presences.models import LignePresence
        from apps.eleves.models import Eleve
        from django.db.models import Count

        ws = wb.active
        ws.title = 'Présences'

        headers = ['Matricule', 'Nom', 'Prénom', 'Classe', 'Présences', 'Absences', 'Retards', 'Taux présence']
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(fill_type='solid', fgColor='27AE60')

        eleves = Eleve.objects.filter(
            inscriptions__annee_scolaire=annee, inscriptions__actif=True
        ).annotate(
            nb_presents=Count('lignes_presence', filter=__import__('django.db.models', fromlist=['Q']).Q(lignes_presence__statut='present')),
            nb_absents=Count('lignes_presence', filter=__import__('django.db.models', fromlist=['Q']).Q(lignes_presence__statut__in=['absent','absent_justifie'])),
            nb_retards=Count('lignes_presence', filter=__import__('django.db.models', fromlist=['Q']).Q(lignes_presence__statut='retard')),
        ).distinct()

        for row, e in enumerate(eleves, 2):
            total = (e.nb_presents or 0) + (e.nb_absents or 0)
            taux  = round(e.nb_presents / total * 100, 1) if total > 0 else 0
            classe = e.classe_actuelle
            ws.cell(row=row, column=1, value=e.matricule)
            ws.cell(row=row, column=2, value=e.nom)
            ws.cell(row=row, column=3, value=e.prenom)
            ws.cell(row=row, column=4, value=str(classe) if classe else '—')
            ws.cell(row=row, column=5, value=e.nb_presents or 0)
            ws.cell(row=row, column=6, value=e.nb_absents or 0)
            ws.cell(row=row, column=7, value=e.nb_retards or 0)
            ws.cell(row=row, column=8, value=f"{taux}%")

    def _export_resultats(self, wb, annee):
        """Onglet : Résultats scolaires"""
        from apps.notes.models import Bulletin
        ws = wb.active
        ws.title = 'Résultats'

        headers = ['Matricule', 'Nom', 'Prénom', 'Classe', 'Période', 'Moyenne', 'Rang', 'Mention']
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(fill_type='solid', fgColor='8E44AD')

        bulletins = Bulletin.objects.filter(
            periode__annee_scolaire=annee
        ).select_related('eleve', 'classe', 'periode').order_by(
            'classe__niveau__ordre', 'classe__lettre', 'rang'
        )

        for row, b in enumerate(bulletins, 2):
            ws.cell(row=row, column=1, value=b.eleve.matricule)
            ws.cell(row=row, column=2, value=b.eleve.nom)
            ws.cell(row=row, column=3, value=b.eleve.prenom)
            ws.cell(row=row, column=4, value=b.classe.nom_complet)
            ws.cell(row=row, column=5, value=str(b.periode))
            ws.cell(row=row, column=6, value=float(b.moyenne_generale) if b.moyenne_generale else None)
            ws.cell(row=row, column=7, value=b.rang)
            ws.cell(row=row, column=8, value=b.get_mention_display() if b.mention else '—')
