# ============================================================
#  apps/statistiques/queries.py
#
#  Requêtes analytiques pour le tableau de bord.
#  On centralise ici toutes les requêtes lourdes pour
#  les réutiliser facilement et les optimiser.
# ============================================================

from django.db.models import Count, Avg, Sum, Q, F
from django.utils import timezone


def get_stats_generales(annee_scolaire):
    """
    Retourne les KPIs principaux du lycée pour une année scolaire.
    """
    from apps.eleves.models import Eleve, Inscription, Classe
    from apps.personnel.models import Enseignant, PersonnelAdmin
    from apps.scolarite.models import FraisScolarite

    annee = annee_scolaire

    nb_eleves = Inscription.objects.filter(
        annee_scolaire=annee, actif=True
    ).values('eleve').distinct().count()

    nb_classes = Classe.objects.filter(annee_scolaire=annee).count()

    nb_enseignants = Enseignant.objects.filter(statut='actif').count()

    nb_personnel_admin = PersonnelAdmin.objects.filter(statut='actif').count()

    # Taux de recouvrement scolarité
    frais = FraisScolarite.objects.filter(annee_scolaire=annee)
    total_du    = frais.aggregate(t=Sum('montant_du'))['t'] or 0
    total_paye  = frais.aggregate(t=Sum('montant_paye'))['t'] or 0
    taux_recouvrement = round(
        float(total_paye) / float(total_du) * 100, 1
    ) if total_du > 0 else 0

    return {
        'nb_eleves':           nb_eleves,
        'nb_classes':          nb_classes,
        'nb_enseignants':      nb_enseignants,
        'nb_personnel_admin':  nb_personnel_admin,
        'total_du':            total_du,
        'total_paye':          total_paye,
        'taux_recouvrement':   taux_recouvrement,
    }


def get_stats_presences(annee_scolaire, nb_jours=30):
    """
    Statistiques de présence sur les N derniers jours.
    Retourne les données pour un graphique d'évolution.
    """
    from apps.presences.models import LignePresence, FeuillePresence
    from datetime import timedelta

    date_debut = timezone.now().date() - timedelta(days=nb_jours)

    lignes = LignePresence.objects.filter(
        feuille__annee_scolaire=annee_scolaire,
        feuille__date__gte=date_debut,
    )

    total    = lignes.count()
    presents = lignes.filter(statut='present').count()
    absents  = lignes.filter(statut__in=['absent', 'absent_justifie']).count()
    retards  = lignes.filter(statut='retard').count()

    taux_presence = round(float(presents) / float(total) * 100, 1) if total > 0 else 0

    return {
        'total':         total,
        'presents':      presents,
        'absents':       absents,
        'retards':       retards,
        'taux_presence': taux_presence,
    }


def get_resultats_par_classe(annee_scolaire, periode=None):
    """
    Résultats scolaires moyens par classe.
    Retourne les données pour un graphique en barres.
    """
    from apps.notes.models import Bulletin
    from apps.eleves.models import Classe

    classes = Classe.objects.filter(
        annee_scolaire=annee_scolaire
    ).select_related('niveau').order_by('niveau__ordre', 'lettre')

    resultats = []
    for classe in classes:
        qs = Bulletin.objects.filter(classe=classe)
        if periode:
            qs = qs.filter(periode=periode)

        agg = qs.aggregate(
            moy=Avg('moyenne_generale'),
            nb=Count('id'),
        )
        resultats.append({
            'classe':    str(classe.nom_complet),
            'moyenne':   round(float(agg['moy']), 2) if agg['moy'] else None,
            'nb_eleves': agg['nb'],
        })

    return resultats


def get_masse_salariale_par_mois(annee):
    """
    Masse salariale mensuelle pour une année donnée.
    Données pour un graphique d'évolution de la masse salariale.
    """
    from apps.paie.models import BulletinSalaire

    data = []
    for mois in range(1, 13):
        agg = BulletinSalaire.objects.filter(
            annee=annee, mois=mois
        ).aggregate(total=Sum('net_a_payer'))

        data.append({
            'mois':  mois,
            'label': dict(BulletinSalaire.MOIS_CHOIX).get(mois, ''),
            'total': float(agg['total'] or 0),
        })

    return data


def get_top_absenteisme(annee_scolaire, limit=10):
    """
    Top des élèves les plus absents de l'année.
    """
    from apps.presences.models import LignePresence
    from apps.eleves.models import Eleve

    return Eleve.objects.filter(
        lignes_presence__feuille__annee_scolaire=annee_scolaire,
        lignes_presence__statut='absent',
    ).annotate(
        nb_absences=Count('lignes_presence')
    ).order_by('-nb_absences')[:limit]


def get_recouvrement_par_niveau(annee_scolaire):
    """
    Taux de recouvrement des frais par niveau scolaire.
    """
    from apps.scolarite.models import TarifScolarite, FraisScolarite
    from apps.eleves.models import Niveau

    niveaux = Niveau.objects.all().order_by('ordre')
    data    = []

    for niveau in niveaux:
        frais = FraisScolarite.objects.filter(
            annee_scolaire=annee_scolaire,
            tarif__niveau=niveau,
        )
        if not frais.exists():
            continue

        agg = frais.aggregate(
            du=Sum('montant_du'),
            paye=Sum('montant_paye'),
        )
        du    = float(agg['du']   or 0)
        paye  = float(agg['paye'] or 0)
        taux  = round(paye / du * 100, 1) if du > 0 else 0

        data.append({
            'niveau': str(niveau),
            'du':     du,
            'paye':   paye,
            'taux':   taux,
        })

    return data
