# ============================================================
#  apps/paie/calculs.py
#
#  Moteur de calcul de la paie du lycée.
#
#  LOGIQUE DE CALCUL :
#  ───────────────────
#  Pour chaque agent (enseignant ou personnel admin) :
#
#  1. SALAIRE DE BASE
#     → défini dans la catégorie professionnelle de l'agent
#     → ou dans son contrat actif (salaire contractuel)
#
#  2. GAINS
#     → Prime d'ancienneté (% du salaire base × années de service)
#     → Indemnité de logement (montant fixe)
#     → Indemnité de transport (montant fixe)
#     → Heures supplémentaires (nb h sup × taux horaire sup)
#     → Autres primes définies dans RubriquePaie
#
#  3. RETENUES
#     → CNSS (% du salaire brut imposable)
#     → IPRB / impôt sur le revenu (barème progressif burkinabè)
#     → Retenue pour absences non justifiées
#     → Avances sur salaire
#
#  4. NET À PAYER = Salaire base + Gains - Retenues
# ============================================================

from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone

from .models import RubriquePaie, BulletinSalaire, LigneBulletin
from apps.core.models import AnneeScolaire


# ============================================================
#  TAUX LÉGAUX (Burkina Faso)
# ============================================================
#
#  Ces taux sont définis par la loi burkinabè.
#  À mettre à jour si la législation change.

TAUX_CNSS_EMPLOYE  = Decimal('5.50')   # 5,5% à la charge de l'employé
TAUX_CNSS_EMPLOYEUR = Decimal('16.00') # 16% à la charge de l'employeur (info)

# Taux horaire d'une heure supplémentaire
# = (salaire mensuel / 173.33) × 1.25
# 173.33 = nombre d'heures mensuelles réglementaires (40h/sem × 52/12)
DIVISEUR_HORAIRE   = Decimal('173.33')
MAJORATION_HEURES_SUP = Decimal('1.25')  # 25% de majoration


def calculer_salaire_base(agent, est_enseignant=True):
    """
    Détermine le salaire de base d'un agent.

    PRIORITÉ :
    1. Contrat actif (salaire contractuel défini dans le contrat)
    2. Catégorie professionnelle (salaire de base de la catégorie)
    3. 0 si rien de défini

    PARAMÈTRES :
        agent         : instance Enseignant ou PersonnelAdmin
        est_enseignant: True si c'est un enseignant

    RETOURNE : Decimal
    """
    # Cherche d'abord dans le contrat actif
    contrat_actif = agent.contrats.filter(statut='actif').first()
    if contrat_actif and contrat_actif.salaire_contractuel > 0:
        return Decimal(str(contrat_actif.salaire_contractuel))

    # Sinon utilise le salaire de base de la catégorie
    if agent.categorie and agent.categorie.salaire_base > 0:
        return Decimal(str(agent.categorie.salaire_base))

    return Decimal('0')


def calculer_prime_anciennete(salaire_base, anciennete_annees):
    """
    Calcule la prime d'ancienneté.

    RÈGLE BURKINABÈ :
    → 2% du salaire de base par année de service
    → Plafonnée à 25% (après 12.5 ans)

    PARAMÈTRES :
        salaire_base      : Decimal
        anciennete_annees : int

    RETOURNE : Decimal
    """
    if anciennete_annees <= 0:
        return Decimal('0')

    taux = min(anciennete_annees * Decimal('2'), Decimal('25'))
    prime = (salaire_base * taux / 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return prime


def calculer_heures_sup(enseignant, salaire_base):
    """
    Calcule le montant des heures supplémentaires d'un enseignant.

    FORMULE :
    taux_horaire = salaire_mensuel / 173.33
    montant      = nb_heures_sup × taux_horaire × 1.25

    PARAMÈTRES :
        enseignant   : instance Enseignant
        salaire_base : Decimal

    RETOURNE : dict avec 'nb_heures', 'montant'
    """
    nb_heures_sup = enseignant.heures_sup_semaine
    # ↑ Propriété définie dans le modèle Enseignant
    #   = max(0, heures_semaine - heures_reglementaires_categorie)

    if nb_heures_sup <= 0 or salaire_base <= 0:
        return {'nb_heures': 0, 'montant': Decimal('0')}

    # Taux horaire mensuel (basé sur 4 semaines par mois)
    taux_horaire_mensuel = (salaire_base / DIVISEUR_HORAIRE * 4).quantize(
        Decimal('1'), rounding=ROUND_HALF_UP
    )

    # Montant total avec majoration de 25%
    montant = (
        nb_heures_sup * taux_horaire_mensuel * MAJORATION_HEURES_SUP
    ).quantize(Decimal('1'), rounding=ROUND_HALF_UP)

    return {
        'nb_heures': nb_heures_sup,
        'montant':   montant,
        'detail':    f"{nb_heures_sup}h × {taux_horaire_mensuel:,.0f} FCFA × 1.25",
    }


def calculer_retenue_cnss(salaire_brut_imposable):
    """
    Calcule la retenue CNSS à la charge de l'employé.
    Taux : 5,5% du salaire brut imposable.

    PARAMÈTRE : Decimal (salaire brut imposable)
    RETOURNE  : Decimal
    """
    return (salaire_brut_imposable * TAUX_CNSS_EMPLOYE / 100).quantize(
        Decimal('1'), rounding=ROUND_HALF_UP
    )


def calculer_retenue_absence(salaire_base, nb_jours_absence, nb_jours_ouvres=26):
    """
    Calcule la retenue pour jours d'absence non justifiés.

    FORMULE :
    retenue = (salaire_base / nb_jours_ouvres) × nb_jours_absence

    PARAMÈTRES :
        salaire_base     : Decimal
        nb_jours_absence : int
        nb_jours_ouvres  : int (26 par défaut au Burkina Faso)

    RETOURNE : Decimal
    """
    if nb_jours_absence <= 0:
        return Decimal('0')

    taux_journalier = salaire_base / nb_jours_ouvres
    retenue = (taux_journalier * nb_jours_absence).quantize(
        Decimal('1'), rounding=ROUND_HALF_UP
    )
    return retenue


def generer_bulletin(agent, mois, annee, annee_scolaire,
                     est_enseignant=True, nb_jours_absence=0,
                     user=None):
    """
    Génère le bulletin de salaire d'un agent pour un mois donné.

    ÉTAPES :
    ────────
    1. Calcule le salaire de base
    2. Applique chaque RubriquePaie active
    3. Calcule les heures sup (si enseignant)
    4. Calcule les retenues (CNSS, absences)
    5. Calcule le net à payer
    6. Crée/met à jour le BulletinSalaire et ses LigneBulletin

    PARAMÈTRES :
        agent          : instance Enseignant ou PersonnelAdmin
        mois           : int (1-12)
        annee          : int (ex: 2024)
        annee_scolaire : instance AnneeScolaire
        est_enseignant : bool
        nb_jours_absence: int (absences non justifiées ce mois)
        user           : User qui génère le bulletin

    RETOURNE : instance BulletinSalaire
    """

    # -- Étape 1 : Salaire de base --
    salaire_base = calculer_salaire_base(agent, est_enseignant)

    # -- Étape 2 : Créer ou récupérer le bulletin --
    kwargs_agent = (
        {'enseignant': agent} if est_enseignant
        else {'personnel_admin': agent}
    )

    bulletin, cree = BulletinSalaire.objects.get_or_create(
        mois=mois,
        annee=annee,
        annee_scolaire=annee_scolaire,
        **kwargs_agent,
        defaults={
            'statut':      'brouillon',
            'salaire_base': salaire_base,
            'genere_par':  user,
        }
    )

    # Si le bulletin existe déjà et est payé → on ne le régénère pas
    if not cree and bulletin.statut == 'paye':
        return bulletin

    # Remet à zéro les montants pour recalcul
    bulletin.salaire_base = salaire_base
    bulletin.genere_par   = user

    # Supprime les anciennes lignes pour les recréer
    bulletin.lignes.all().delete()

    # -- Étape 3 : Appliquer les rubriques de paie --
    rubriques    = RubriquePaie.objects.filter(est_active=True).order_by('ordre_affichage')
    total_gains  = salaire_base  # Le salaire de base est toujours un gain
    total_retenues = Decimal('0')
    salaire_brut_imposable = salaire_base

    lignes_a_creer = []

    for rubrique in rubriques:
        # Ignore les rubriques calculées automatiquement (gérées séparément)
        if rubrique.mode_calcul == 'formule':
            continue

        # Cas spécial : prime d'ancienneté
        if rubrique.code == 'PRIME_ANC':
            montant = calculer_prime_anciennete(
                salaire_base,
                agent.anciennete_annees
            )
            detail = f"{agent.anciennete_annees} an(s) × 2%"
        else:
            montant = rubrique.calculer_montant(salaire_base)
            detail  = ''

        if montant == 0:
            continue

        # Accumule les totaux
        if rubrique.type_rubrique == 'gain':
            total_gains += montant
            if rubrique.est_imposable:
                salaire_brut_imposable += montant
        else:
            total_retenues += montant

        lignes_a_creer.append(LigneBulletin(
            bulletin=bulletin,
            rubrique=rubrique,
            montant=montant,
            detail_calcul=detail,
        ))

    # -- Étape 4 : Heures supplémentaires (enseignants) --
    heures_sup_result = {'nb_heures': 0, 'montant': Decimal('0')}
    if est_enseignant:
        heures_sup_result = calculer_heures_sup(agent, salaire_base)
        if heures_sup_result['montant'] > 0:
            # Cherche ou crée la rubrique heures sup
            rubrique_hsup, _ = RubriquePaie.objects.get_or_create(
                code='HEURES_SUP',
                defaults={
                    'nom':            'Heures supplémentaires',
                    'type_rubrique':  'gain',
                    'mode_calcul':    'formule',
                    'est_imposable':  True,
                    'ordre_affichage': 50,
                }
            )
            total_gains += heures_sup_result['montant']
            salaire_brut_imposable += heures_sup_result['montant']
            lignes_a_creer.append(LigneBulletin(
                bulletin=bulletin,
                rubrique=rubrique_hsup,
                montant=heures_sup_result['montant'],
                detail_calcul=heures_sup_result.get('detail', ''),
            ))

    # -- Étape 5 : Retenue CNSS --
    retenue_cnss = calculer_retenue_cnss(salaire_brut_imposable)
    rubrique_cnss, _ = RubriquePaie.objects.get_or_create(
        code='RET_CNSS',
        defaults={
            'nom':              'Cotisation CNSS (5,5%)',
            'type_rubrique':    'retenue',
            'mode_calcul':      'formule',
            'taux_pourcentage': Decimal('5.50'),
            'est_imposable':    False,
            'ordre_affichage':  90,
        }
    )
    total_retenues += retenue_cnss
    lignes_a_creer.append(LigneBulletin(
        bulletin=bulletin,
        rubrique=rubrique_cnss,
        montant=retenue_cnss,
        detail_calcul=f"5,5% × {salaire_brut_imposable:,.0f} FCFA",
    ))

    # -- Étape 6 : Retenue absences --
    retenue_absence = Decimal('0')
    if nb_jours_absence > 0:
        retenue_absence = calculer_retenue_absence(salaire_base, nb_jours_absence)
        rubrique_abs, _ = RubriquePaie.objects.get_or_create(
            code='RET_ABSENCE',
            defaults={
                'nom':           'Retenue absences non justifiées',
                'type_rubrique': 'retenue',
                'mode_calcul':   'formule',
                'ordre_affichage': 95,
            }
        )
        total_retenues += retenue_absence
        lignes_a_creer.append(LigneBulletin(
            bulletin=bulletin,
            rubrique=rubrique_abs,
            montant=retenue_absence,
            detail_calcul=f"{nb_jours_absence} jour(s) d'absence",
        ))

    # -- Étape 7 : Sauvegarde en masse --
    LigneBulletin.objects.bulk_create(lignes_a_creer)

    # -- Étape 8 : Met à jour les totaux du bulletin --
    net_a_payer = total_gains - total_retenues

    bulletin.total_gains             = total_gains
    bulletin.total_retenues          = total_retenues
    bulletin.net_a_payer             = max(Decimal('0'), net_a_payer)
    bulletin.nb_heures_sup           = heures_sup_result['nb_heures']
    bulletin.montant_heures_sup      = heures_sup_result['montant']
    bulletin.nb_jours_absence        = nb_jours_absence
    bulletin.montant_retenue_absence = retenue_absence
    bulletin.save()

    return bulletin


def generer_bulletins_masse(mois, annee, annee_scolaire, user=None):
    """
    Génère les bulletins de TOUT le personnel pour un mois donné.

    RETOURNE :
        dict avec les statistiques de génération
    """
    from apps.personnel.models import Enseignant, PersonnelAdmin

    bulletins_generes = 0
    erreurs           = []

    # -- Enseignants actifs --
    for enseignant in Enseignant.objects.filter(statut='actif').select_related('categorie'):
        try:
            generer_bulletin(
                agent=enseignant,
                mois=mois,
                annee=annee,
                annee_scolaire=annee_scolaire,
                est_enseignant=True,
                user=user,
            )
            bulletins_generes += 1
        except Exception as e:
            erreurs.append(f"{enseignant.nom_complet} : {str(e)}")

    # -- Personnel administratif actif --
    for agent in PersonnelAdmin.objects.filter(statut='actif').select_related('categorie'):
        try:
            generer_bulletin(
                agent=agent,
                mois=mois,
                annee=annee,
                annee_scolaire=annee_scolaire,
                est_enseignant=False,
                user=user,
            )
            bulletins_generes += 1
        except Exception as e:
            erreurs.append(f"{agent.nom_complet} : {str(e)}")

    return {
        'bulletins_generes': bulletins_generes,
        'erreurs':           erreurs,
        'total_erreurs':     len(erreurs),
    }
