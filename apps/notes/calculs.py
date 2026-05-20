# ============================================================
#  apps/notes/calculs.py
#
#  Le moteur de calcul des notes.
#  Ce fichier contient TOUTE la logique de calcul :
#  moyennes, rangs, statistiques de classe, génération bulletins.
#
#  ON SÉPARE LES CALCULS DES VUES car :
#  - Les calculs sont réutilisables (vues, commandes, tâches Celery)
#  - Les tests unitaires sont plus faciles
#  - Le code est plus lisible
# ============================================================

from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Avg, Max, Min, Count, Q

from .models import Note, Bulletin, LigneBulletin, Periode
from apps.eleves.models import Eleve, Inscription
from apps.emploi_du_temps.models import Matiere
from apps.core.models import AnneeScolaire


def calculer_moyenne_eleve_matiere(eleve, matiere, periode):
    """
    Calcule la moyenne d'un élève dans une matière pour une période.

    FORMULE :
    ─────────
    moyenne = somme(note × coeff_eval) / somme(coeff_eval)

    Exemple :
      Contrôle 1 : 14/20 coefficient 1
      Contrôle 2 : 16/20 coefficient 1
      Composition : 12/20 coefficient 2
      → moyenne = (14×1 + 16×1 + 12×2) / (1+1+2) = 54/4 = 13.50

    PARAMÈTRES :
        eleve   : instance de Eleve
        matiere : instance de Matiere
        periode : instance de Periode

    RETOURNE :
        Decimal ou None si aucune note
    """
    notes = Note.objects.filter(
        eleve=eleve,
        matiere=matiere,
        periode=periode,
    )

    if not notes.exists():
        return None

    # Calcul de la moyenne pondérée
    somme_ponderee = Decimal('0')
    somme_coeffs   = Decimal('0')

    for note in notes:
        # Convertit la note sur 20 si nécessaire
        valeur_sur_20 = (note.valeur / note.note_sur) * 20
        coeff         = Decimal(str(note.coefficient))

        somme_ponderee += valeur_sur_20 * coeff
        somme_coeffs   += coeff

    if somme_coeffs == 0:
        return None

    moyenne = somme_ponderee / somme_coeffs

    # Arrondit à 2 décimales (0.005 → arrondi supérieur)
    return moyenne.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def calculer_moyenne_generale(eleve, periode, classe):
    """
    Calcule la moyenne générale d'un élève pour une période.

    FORMULE :
    ─────────
    moy_generale = somme(moy_matière × coeff_matière) / somme(coeff_matière)

    Seules les matières avec au moins une note sont prises en compte.

    RETOURNE :
        dict avec 'moyenne', 'details' (par matière), 'nb_matieres'
    """
    # Récupère toutes les matières qui ont des notes pour cet élève
    matieres_avec_notes = Matiere.objects.filter(
        notes__eleve=eleve,
        notes__periode=periode,
    ).distinct()

    if not matieres_avec_notes.exists():
        return {'moyenne': None, 'details': [], 'nb_matieres': 0}

    details         = []
    somme_ponderee  = Decimal('0')
    somme_coeffs    = Decimal('0')

    for matiere in matieres_avec_notes.order_by('nom'):
        moy = calculer_moyenne_eleve_matiere(eleve, matiere, periode)
        if moy is not None:
            coeff = Decimal(str(matiere.coefficient))
            somme_ponderee += moy * coeff
            somme_coeffs   += coeff
            details.append({
                'matiere': matiere,
                'moyenne': moy,
                'coeff':   matiere.coefficient,
            })

    if somme_coeffs == 0:
        return {'moyenne': None, 'details': details, 'nb_matieres': 0}

    moyenne_generale = (somme_ponderee / somme_coeffs).quantize(
        Decimal('0.01'), rounding=ROUND_HALF_UP
    )

    return {
        'moyenne':     moyenne_generale,
        'details':     details,
        'nb_matieres': len(details),
    }


def calculer_stats_classe_matiere(classe, matiere, periode):
    """
    Calcule les statistiques de toute la classe pour une matière.

    RETOURNE :
        dict avec 'moyenne_classe', 'max', 'min', 'nb_eleves'
    """
    # Récupère tous les élèves inscrits dans cette classe
    eleves_inscrits = Eleve.objects.filter(
        inscriptions__classe=classe,
        inscriptions__annee_scolaire=periode.annee_scolaire,
        inscriptions__actif=True,
    )

    moyennes = []
    for eleve in eleves_inscrits:
        moy = calculer_moyenne_eleve_matiere(eleve, matiere, periode)
        if moy is not None:
            moyennes.append(float(moy))

    if not moyennes:
        return {
            'moyenne_classe': None,
            'max': None,
            'min': None,
            'nb_eleves': 0,
        }

    return {
        'moyenne_classe': round(sum(moyennes) / len(moyennes), 2),
        'max':            max(moyennes),
        'min':            min(moyennes),
        'nb_eleves':      len(moyennes),
    }


def generer_bulletin(eleve, periode, classe):
    """
    Génère (ou regénère) le bulletin d'un élève pour une période.

    ÉTAPES :
    1. Calcule la moyenne de chaque matière
    2. Calcule la moyenne générale
    3. Crée ou met à jour les LigneBulletin
    4. Crée ou met à jour le Bulletin

    RETOURNE : instance de Bulletin

    UTILISATION :
        bulletin = generer_bulletin(eleve, periode, classe)
        print(bulletin.moyenne_generale)
    """
    # Calcul des résultats
    resultats = calculer_moyenne_generale(eleve, periode, classe)

    # Crée ou récupère le bulletin existant
    bulletin, cree = Bulletin.objects.get_or_create(
        eleve=eleve,
        periode=periode,
        defaults={'classe': classe}
    )
    # ↑ get_or_create : cherche un bulletin existant.
    #   Si trouvé → le retourne.
    #   Si non trouvé → le crée avec les 'defaults'.
    #   Retourne (objet, True/False) → True si créé

    # Met à jour la moyenne générale
    bulletin.moyenne_generale = resultats['moyenne']
    bulletin.classe           = classe
    bulletin.mention          = bulletin.get_mention_from_moyenne()
    bulletin.save()

    # Crée/met à jour une LigneBulletin pour chaque matière
    for detail in resultats['details']:
        matiere = detail['matiere']

        # Stats de la classe pour cette matière
        stats = calculer_stats_classe_matiere(classe, matiere, periode)

        ligne, _ = LigneBulletin.objects.update_or_create(
            # ↑ update_or_create : cherche la ligne existante et la met à jour,
            #   ou la crée si elle n'existe pas
            bulletin=bulletin,
            matiere=matiere,
            defaults={
                'moyenne':             detail['moyenne'],
                'appreciation':        '',
                'moyenne_classe':      stats['moyenne_classe'],
                'moyenne_max_classe':  stats['max'],
                'moyenne_min_classe':  stats['min'],
            }
        )
        # Appréciation automatique si pas déjà saisie
        if not ligne.appreciation:
            ligne.appreciation = ligne.appreciation_auto
            ligne.save()

    return bulletin


def calculer_rangs_classe(classe, periode):
    """
    Calcule et enregistre le rang de chaque élève dans la classe.

    MÉTHODE :
    ─────────
    1. Récupère tous les bulletins de la classe pour cette période
    2. Trie par moyenne générale décroissante
    3. Assigne le rang (1 = meilleur)
    4. Calcule aussi les stats globales de la classe

    APPELER CETTE FONCTION après avoir généré tous les bulletins.

    UTILISATION :
        calculer_rangs_classe(classe, periode)
        → met à jour les rangs dans la BDD
    """
    bulletins = Bulletin.objects.filter(
        classe=classe,
        periode=periode,
        moyenne_generale__isnull=False,
    ).order_by('-moyenne_generale')
    # ↑ Tri décroissant : le meilleur en premier

    if not bulletins.exists():
        return

    # Calcule les statistiques globales
    moyennes = [float(b.moyenne_generale) for b in bulletins]
    moy_classe = round(sum(moyennes) / len(moyennes), 2)
    moy_max    = max(moyennes)
    moy_min    = min(moyennes)
    effectif   = len(moyennes)

    # Assigne les rangs
    rang_actuel  = 1
    moy_precedente = None

    for i, bulletin in enumerate(bulletins):
        moy = float(bulletin.moyenne_generale)

        # Gestion des ex-aequo : même moyenne = même rang
        if moy != moy_precedente:
            rang_actuel = i + 1
        moy_precedente = moy

        # Met à jour le bulletin
        Bulletin.objects.filter(pk=bulletin.pk).update(
            rang=rang_actuel,
            effectif_classe=effectif,
            moyenne_classe=moy_classe,
            moyenne_max_classe=moy_max,
            moyenne_min_classe=moy_min,
        )

    # Met à jour aussi les rangs par matière
    _calculer_rangs_matieres(classe, periode)


def _calculer_rangs_matieres(classe, periode):
    """
    Calcule le rang de chaque élève dans chaque matière.
    Fonction interne (le _ devant = convention Python pour "privée").
    """
    # Récupère toutes les matières avec des notes pour cette classe/période
    matieres = Matiere.objects.filter(
        notes__classe=classe,
        notes__periode=periode,
    ).distinct()

    for matiere in matieres:
        # Récupère les lignes de bulletin pour cette matière, triées par moyenne
        lignes = LigneBulletin.objects.filter(
            bulletin__classe=classe,
            bulletin__periode=periode,
            matiere=matiere,
            moyenne__isnull=False,
        ).order_by('-moyenne')

        rang_actuel    = 1
        moy_precedente = None

        for i, ligne in enumerate(lignes):
            moy = float(ligne.moyenne)
            if moy != moy_precedente:
                rang_actuel = i + 1
            moy_precedente = moy

            LigneBulletin.objects.filter(pk=ligne.pk).update(rang_matiere=rang_actuel)


def generer_bulletins_classe(classe, periode):
    """
    Génère les bulletins de TOUS les élèves d'une classe.

    C'est la fonction principale appelée depuis la vue
    "Générer les bulletins de la classe".

    RETOURNE : dict avec statistiques de génération
    """
    from apps.eleves.models import Inscription

    # Récupère tous les élèves inscrits
    inscriptions = Inscription.objects.filter(
        classe=classe,
        annee_scolaire=periode.annee_scolaire,
        actif=True,
    ).select_related('eleve')

    bulletins_generes    = 0
    bulletins_sans_notes = 0

    for inscription in inscriptions:
        eleve     = inscription.eleve
        resultats = calculer_moyenne_generale(eleve, periode, classe)

        if resultats['nb_matieres'] > 0:
            generer_bulletin(eleve, periode, classe)
            bulletins_generes += 1
        else:
            bulletins_sans_notes += 1

    # Calcule les rangs une fois que tous les bulletins sont générés
    calculer_rangs_classe(classe, periode)

    return {
        'total':              inscriptions.count(),
        'bulletins_generes':  bulletins_generes,
        'sans_notes':         bulletins_sans_notes,
    }
