"""
============================================================
  scripts/generer_donnees_test.py

  Script de génération de données de test réalistes
  pour le Gestionnaire de Lycée Burkinabè.

  UTILISATION :
    python manage.py shell < scripts/generer_donnees_test.py
  
  OU via manage.py :
    python manage.py runscript generer_donnees_test

  CE QUE CE SCRIPT CRÉE :
  ─────────────────────────
  ✓ 1 Lycée (Lycée Municipal de Ouagadougou)
  ✓ 1 Année scolaire 2024-2025 (active)
  ✓ 7 Niveaux (6ème → Terminale)
  ✓ 5 Classes (Tle D, 1ère C, 2nde A, 3ème B, 6ème A)
  ✓ 8 Enseignants avec comptes utilisateurs
  ✓ 3 Personnel administratif
  ✓ 60 Élèves répartis dans les classes
  ✓ Inscriptions des élèves dans les classes
  ✓ 3 Périodes (Trimestres 1, 2, 3)
  ✓ Notes pour tous les élèves
  ✓ Feuilles de présence (30 jours)
  ✓ Frais de scolarité + paiements partiels
  ✓ Bulletins de salaire du mois courant
  ✓ Annonces de communication
  ✓ Créneaux horaires dans l'emploi du temps
============================================================
"""

import os
import sys
import django
import random
from datetime import date, timedelta, datetime
from decimal import Decimal

# ── Configuration Django ────────────────────────────────────
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

# ── Imports des modèles ─────────────────────────────────────
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from apps.core.models import User, AnneeScolaire, Lycee
from apps.eleves.models import Niveau, Classe, Eleve, Tuteur, Inscription, LienFamilial
from apps.personnel.models import Enseignant, PersonnelAdmin, Categorie, Contrat
from apps.emploi_du_temps.models import Matiere, Salle, CreneauHoraire, Creneau
from apps.presences.models import FeuillePresence, LignePresence
from apps.notes.models import Periode, Note, Bulletin, LigneBulletin
from apps.scolarite.models import TarifScolarite, FraisScolarite, Paiement
from apps.paie.models import RubriquePaie, BulletinSalaire, LigneBulletin as LignePaie
from apps.communication.models import Annonce


# ============================================================
#  DONNÉES BURKINABÈ RÉALISTES
# ============================================================

NOMS_FAMILLE = [
    "KABORÉ", "OUÉDRAOGO", "SAWADOGO", "TRAORÉ", "COMPAORÉ",
    "ZONGO", "BELEM", "TAPSOBA", "SANKARA", "DIALLO",
    "COULIBALY", "NIKIEMA", "YAMEOGO", "BASSOLE", "TIENDRÉBÉOGO",
    "GUIGMA", "BADINI", "ZAGRÉ", "LANKOANDÉ", "SOME",
    "DABIRÉ", "HIEN", "PALÉ", "BARRY", "SY",
    "SAWADOGO", "OUATTARA", "KONATÉ", "DIABATÉ", "BONI",
]

PRENOMS_M = [
    "Ablassé", "Adama", "Boureima", "Cheick", "Dramane",
    "Edouard", "Flavien", "Guillaume", "Hamidou", "Idrissa",
    "Jacques", "Karim", "Lamine", "Moussa", "Noufou",
    "Oumarou", "Pascal", "Rasmané", "Seydou", "Théophile",
    "Urbain", "Valentin", "Wendé", "Xavier", "Youssouf",
    "Zakaria", "Aristide", "Barnabé", "Célestin", "Daouda",
]

PRENOMS_F = [
    "Aïssata", "Aminata", "Bintou", "Clarisse", "Dibora",
    "Edwige", "Fatoumata", "Grâce", "Haoua", "Inès",
    "Joséphine", "Kadiatou", "Lalla", "Mariama", "Nathalie",
    "Odette", "Pascaline", "Raïssa", "Salimata", "Thérèse",
    "Ursule", "Victorine", "Wend-Panga", "Yacine", "Zénabou",
    "Alice", "Béatrice", "Corine", "Delphine", "Euphrasie",
]

SPECIALITES = [
    ("Mathématiques", "MATH"),
    ("Physique-Chimie", "PC"),
    ("Sciences de la Vie et de la Terre", "SVT"),
    ("Français", "FR"),
    ("Histoire-Géographie", "HG"),
    ("Anglais", "ANG"),
    ("Philosophie", "PHILO"),
    ("Éducation Physique et Sportive", "EPS"),
]

QUARTIERS = [
    "Gounghin", "Pissy", "Tampouy", "Karpala", "Cissin",
    "Dassasgho", "Bogodogo", "Sig-Noghin", "Wemtenga", "Paspanga",
    "Nonsin", "Kamsaoghin", "Zogona", "Hamdalaye", "Bilbalogho",
]

def nom_aleatoire():
    return random.choice(NOMS_FAMILLE)

def prenom_masculin():
    return random.choice(PRENOMS_M)

def prenom_feminin():
    return random.choice(PRENOMS_F)

def telephone_bf():
    """Génère un numéro de téléphone burkinabè réaliste"""
    prefixes = ["70", "71", "72", "73", "74", "75", "76", "77",
                "60", "61", "62", "65", "20", "25", "50", "55"]
    prefix = random.choice(prefixes)
    suffix = "".join([str(random.randint(0, 9)) for _ in range(6)])
    return f"{prefix} {suffix[:2]} {suffix[2:4]} {suffix[4:]}"

def date_naissance_lyceen():
    """Date de naissance pour un lycéen (15-22 ans)"""
    today = date.today()
    age = random.randint(15, 22)
    annee = today.year - age
    mois  = random.randint(1, 12)
    jour  = random.randint(1, 28)
    return date(annee, mois, jour)

def quartier_ouaga():
    return f"Secteur {random.randint(1,30)}, {random.choice(QUARTIERS)}, Ouagadougou"


def sep(titre):
    """Affiche un séparateur visuel dans la console"""
    print(f"\n{'='*55}")
    print(f"  {titre}")
    print(f"{'='*55}")

def ok(msg):
    print(f"  ✓ {msg}")

def info(msg):
    print(f"  → {msg}")


# ============================================================
#  ÉTAPE 0 : NETTOYAGE (optionnel)
# ============================================================
sep("NETTOYAGE DES DONNÉES EXISTANTES")

# On ne supprime pas l'utilisateur admin existant
User.objects.filter(is_superuser=False).delete()
ok("Utilisateurs non-admin supprimés")

# Supprime les données métier
for model in [LignePaie, BulletinSalaire, Paiement, FraisScolarite,
              LigneBulletin, Note, Bulletin, Periode,
              LignePresence, FeuillePresence,
              Creneau, CreneauHoraire, Salle,
              Inscription, LienFamilial, Eleve, Tuteur, Classe, Niveau,
              Contrat, Enseignant, PersonnelAdmin, Categorie,
              Matiere, TarifScolarite, Annonce, AnneeScolaire, Lycee]:
    try:
        count = model.objects.count()
        model.objects.all().delete()
        ok(f"{model.__name__} — {count} supprimé(s)")
    except Exception as e:
        info(f"{model.__name__} — ignoré ({e})")


# ============================================================
#  ÉTAPE 1 : LYCÉE
# ============================================================
sep("CRÉATION DU LYCÉE")

lycee = Lycee.objects.create(
    nom="Lycée Municipal Wend-Panga de Ouagadougou",
    acronyme="LMWPO",
    adresse="Avenue de la Nation, Secteur 4, Ouagadougou 01 BP 7021",
    telephone="25 30 61 42",
    email="lmwpo@education.gov.bf",
    devise="Le Savoir pour l'Avenir",
    ministere="Ministère de l'Éducation Nationale, de l'Alphabétisation et de la Promotion des Langues Nationales",
)
ok(f"Lycée créé : {lycee.nom}")


# ============================================================
#  ÉTAPE 2 : ANNÉE SCOLAIRE
# ============================================================
sep("ANNÉE SCOLAIRE")

annee = AnneeScolaire.objects.create(
    libelle="2024-2025",
    date_debut=date(2024, 10, 1),
    date_fin=date(2025, 7, 31),
    active=True,
)
ok(f"Année scolaire : {annee.libelle} (active)")


# ============================================================
#  ÉTAPE 3 : NIVEAUX
# ============================================================
sep("NIVEAUX SCOLAIRES")

niveaux_data = [
    ("6EME", "6ème", 1),
    ("5EME", "5ème", 2),
    ("4EME", "4ème", 3),
    ("3EME", "3ème", 4),
    ("2NDE", "2nde", 5),
    ("1ERE", "1ère", 6),
    ("TLE",  "Terminale", 7),
]

niveaux = {}
for code, label, ordre in niveaux_data:
    n = Niveau.objects.create(nom=code, ordre=ordre)
    niveaux[code] = n
    ok(f"Niveau : {label}")


# ============================================================
#  ÉTAPE 4 : MATIÈRES
# ============================================================
sep("MATIÈRES")

matieres_data = [
    ("Mathématiques",                    "MATH",  "#3498db", 5, True),
    ("Physique-Chimie",                  "PC",    "#9b59b6", 4, True),
    ("Sciences de la Vie et de la Terre","SVT",   "#2ecc71", 4, True),
    ("Français",                         "FR",    "#e74c3c", 4, True),
    ("Histoire-Géographie",              "HG",    "#f39c12", 3, True),
    ("Anglais",                          "ANG",   "#1abc9c", 3, True),
    ("Philosophie",                      "PHILO", "#e67e22", 3, True),
    ("Éducation Physique et Sportive",   "EPS",   "#27ae60", 2, True),
    ("Informatique",                     "INFO",  "#2980b9", 2, True),
    ("Éducation Civique et Morale",      "ECM",   "#c0392b", 1, False),
]

matieres = {}
for nom, code, couleur, coeff, principale in matieres_data:
    m = Matiere.objects.create(
        nom=nom, code=code, couleur=couleur,
        coefficient=coeff, est_principale=principale
    )
    matieres[code] = m
    ok(f"Matière : {nom} (coeff {coeff})")


# ============================================================
#  ÉTAPE 5 : SALLES
# ============================================================
sep("SALLES")

salles_data = [
    ("Salle A1", "classe", 65), ("Salle A2", "classe", 65),
    ("Salle B1", "classe", 60), ("Salle B2", "classe", 60),
    ("Salle C1", "classe", 55), ("Salle C2", "classe", 55),
    ("Laboratoire SVT",  "labo",  40),
    ("Laboratoire PC",   "labo",  40),
    ("Salle Informatique", "info", 30),
    ("Terrain de sport", "sport", 200),
]

salles = {}
for nom, type_s, cap in salles_data:
    s = Salle.objects.create(nom=nom, type_salle=type_s, capacite=cap)
    salles[nom] = s
    ok(f"Salle : {nom}")


# ============================================================
#  ÉTAPE 6 : CRÉNEAUX HORAIRES
# ============================================================
sep("CRÉNEAUX HORAIRES")

from datetime import time
horaires_data = [
    ("Créneau 1", time(7, 30), time(9, 30), 1),
    ("Créneau 2", time(9, 30), time(11, 30), 2),
    ("Créneau 3", time(12, 30), time(14, 30), 3),
    ("Créneau 4", time(14, 30), time(16, 30), 4),
    ("Créneau 5", time(16, 30), time(18, 0), 5),
]

horaires = {}
for nom, debut, fin, ordre in horaires_data:
    h = CreneauHoraire.objects.create(
        nom=nom, heure_debut=debut, heure_fin=fin, ordre=ordre
    )
    horaires[nom] = h
    ok(f"Horaire : {nom} ({debut.strftime('%H:%M')} - {fin.strftime('%H:%M')})")


# ============================================================
#  ÉTAPE 7 : CATÉGORIES PROFESSIONNELLES
# ============================================================
sep("CATÉGORIES PROFESSIONNELLES")

categories_data = [
    ("Professeur Certifié", "enseignant",    180000, 18),
    ("Professeur BEPC",     "enseignant",    120000, 20),
    ("Vacataire",           "enseignant",     80000, 18),
    ("Censeur",             "administratif", 200000, 40),
    ("Secrétaire",          "administratif", 100000, 40),
    ("Surveillant",         "administratif",  90000, 40),
]

categories = {}
for nom, type_p, salaire, heures in categories_data:
    c = Categorie.objects.create(
        nom=nom,
        type_personnel=type_p,
        salaire_base=Decimal(str(salaire)),
        heures_reglementaires=heures,
    )
    categories[nom] = c
    ok(f"Catégorie : {nom} ({salaire:,} FCFA)")


# ============================================================
#  ÉTAPE 8 : ENSEIGNANTS
# ============================================================
sep("ENSEIGNANTS")

enseignants_data = [
    (prenom_masculin(), "KABORÉ",    "Mathématiques",  "Professeur Certifié", 20, "2015-09-01"),
    (prenom_feminin(),  "OUÉDRAOGO", "Physique-Chimie","Professeur Certifié", 18, "2018-10-01"),
    (prenom_masculin(), "SAWADOGO",  "SVT",             "Professeur BEPC",    20, "2020-10-01"),
    (prenom_feminin(),  "TRAORÉ",    "Français",        "Professeur Certifié", 18, "2012-09-01"),
    (prenom_masculin(), "COMPAORÉ",  "Histoire-Géographie","Professeur BEPC", 22, "2019-10-01"),
    (prenom_feminin(),  "ZONGO",     "Anglais",         "Professeur Certifié", 18, "2016-09-01"),
    (prenom_masculin(), "BELEM",     "Philosophie",     "Vacataire",          18, "2022-10-01"),
    (prenom_masculin(), "TAPSOBA",   "Éducation Physique et Sportive","Vacataire",18,"2021-10-01"),
]

enseignants = []
for i, (prenom, nom, specialite, cat_nom, heures, date_service) in enumerate(enseignants_data):
    username = f"{prenom[0].lower()}.{nom.lower()}{i+1}"
    user = User.objects.create(
        username=username,
        first_name=prenom,
        last_name=nom,
        email=f"{username}@lmwpo.edu.bf",
        telephone=telephone_bf(),
        role='enseignant',
        password=make_password('Lycee2024!'),
    )
    ens = Enseignant.objects.create(
        user=user,
        categorie=categories[cat_nom],
        specialite=specialite,
        heures_semaine=heures,
        date_prise_service=date(*[int(x) for x in date_service.split('-')]),
        banque="Banque Atlantique BF",
        numero_compte=f"BF{random.randint(10000000, 99999999)}",
    )
    # Contrat
    Contrat.objects.create(
        enseignant=ens,
        type_contrat=random.choice(['cdi', 'cdd', 'vacataire']),
        date_debut=date(*[int(x) for x in date_service.split('-')]),
        salaire_contractuel=categories[cat_nom].salaire_base,
        statut='actif',
    )
    enseignants.append(ens)
    ok(f"Enseignant : {prenom} {nom} ({specialite}) — login: {username} / Lycee2024!")


# ============================================================
#  ÉTAPE 9 : PERSONNEL ADMINISTRATIF
# ============================================================
sep("PERSONNEL ADMINISTRATIF")

admin_data = [
    (prenom_masculin(), "SANKARA",  "censeur",    "Censeur"),
    (prenom_feminin(),  "NIKIEMA",  "secretaire", "Secrétaire"),
    (prenom_masculin(), "YAMEOGO", "surveillant", "Surveillant"),
]

personnel_admin = []
for prenom, nom, poste, cat_nom in admin_data:
    username = f"adm.{prenom[0].lower()}{nom.lower()}"
    user = User.objects.create(
        username=username,
        first_name=prenom,
        last_name=nom,
        email=f"{username}@lmwpo.edu.bf",
        telephone=telephone_bf(),
        role='censeur' if poste == 'censeur' else 'admin',
        password=make_password('Lycee2024!'),
    )
    agent = PersonnelAdmin.objects.create(
        user=user,
        poste=poste,
        categorie=categories.get(cat_nom, categories["Surveillant"]),
        date_prise_service=date(2018, 10, 1),
    )
    personnel_admin.append(agent)
    ok(f"Admin : {prenom} {nom} ({poste}) — login: {username} / Lycee2024!")


# ============================================================
#  ÉTAPE 10 : CLASSES
# ============================================================
sep("CLASSES")

classes_data = [
    ("TLE",  "D", "D",    60, 0),  # Terminale D
    ("TLE",  "A", "A",    60, 1),  # Terminale A
    ("1ERE", "C", "C",    60, 2),  # 1ère C
    ("2NDE", "A", "NONE", 65, 3),  # 2nde A
    ("3EME", "B", "NONE", 65, 4),  # 3ème B
    ("6EME", "A", "NONE", 70, 5),  # 6ème A
]

classes = {}
for niv_code, lettre, serie, effectif, prof_idx in classes_data:
    c = Classe.objects.create(
        niveau=niveaux[niv_code],
        lettre=lettre,
        serie=serie,
        effectif_max=effectif,
        professeur_principal=enseignants[prof_idx],
        annee_scolaire=annee,
    )
    classes[f"{niv_code}_{lettre}"] = c
    ok(f"Classe : {c.nom_complet}")


# ============================================================
#  ÉTAPE 11 : ÉLÈVES + TUTEURS + INSCRIPTIONS
# ============================================================
sep("ÉLÈVES (60 élèves répartis dans 6 classes)")

# Répartition : 12 élèves par classe (6 garçons, 6 filles)
all_eleves = []
all_inscriptions = []

for cle, classe in classes.items():
    for i in range(12):
        sexe = 'M' if i < 6 else 'F'
        nom    = nom_aleatoire()
        prenom = prenom_masculin() if sexe == 'M' else prenom_feminin()
        ddn    = date_naissance_lyceen()

        eleve = Eleve.objects.create(
            nom=nom,
            prenom=prenom,
            sexe=sexe,
            date_naissance=ddn,
            lieu_naissance=f"{random.choice(['Ouagadougou', 'Bobo-Dioulasso', 'Koudougou', 'Banfora', 'Dédougou'])}",
            nationalite="Burkinabè",
            statut='actif',
            est_redoublant=random.random() < 0.1,
        )

        # Tuteur (père ou mère)
        tuteur_sexe    = random.choice(['pere', 'mere'])
        tuteur_prenom  = prenom_masculin() if tuteur_sexe == 'pere' else prenom_feminin()
        tuteur = Tuteur.objects.create(
            nom=nom,
            prenom=tuteur_prenom,
            lien_parente=tuteur_sexe,
            telephone=telephone_bf(),
            telephone2=telephone_bf() if random.random() > 0.5 else '',
            adresse=quartier_ouaga(),
            profession=random.choice([
                "Commerçant(e)", "Fonctionnaire", "Enseignant(e)", "Agriculteur",
                "Chauffeur", "Artisan", "Infirmier(ère)", "Sans emploi",
                "Militaire", "Agent de sécurité"
            ]),
        )
        LienFamilial.objects.create(
            eleve=eleve, tuteur=tuteur, est_principal=True, peut_recuperer=True
        )

        # Inscription dans la classe
        insc = Inscription.objects.create(
            eleve=eleve,
            classe=classe,
            annee_scolaire=annee,
            date_inscription=date(2024, 10, 1),
            actif=True,
            resultat='en_cours',
        )

        all_eleves.append(eleve)
        all_inscriptions.append(insc)

ok(f"{len(all_eleves)} élèves créés avec tuteurs et inscriptions")


# ============================================================
#  ÉTAPE 12 : TARIFS DE SCOLARITÉ + FRAIS
# ============================================================
sep("TARIFS & FRAIS DE SCOLARITÉ")

tarifs_par_niveau = {
    "6EME": (45000, 5000),
    "5EME": (45000, 5000),
    "4EME": (50000, 5000),
    "3EME": (55000, 5000),
    "2NDE": (65000, 7500),
    "1ERE": (75000, 7500),
    "TLE":  (85000, 10000),
}

tarifs = {}
for code, (montant, inscription) in tarifs_par_niveau.items():
    tarif = TarifScolarite.objects.create(
        annee_scolaire=annee,
        niveau=niveaux[code],
        montant_total=Decimal(str(montant)),
        frais_inscription=Decimal(str(inscription)),
        nb_tranches=3,
    )
    tarifs[code] = tarif
    ok(f"Tarif {niveaux[code]} : {montant:,} FCFA")

# Frais de scolarité pour chaque élève
nb_frais = 0
for insc in all_inscriptions:
    niveau_code = insc.classe.niveau.nom
    tarif = tarifs.get(niveau_code)
    if not tarif:
        continue

    frais = FraisScolarite.objects.create(
        eleve=insc.eleve,
        annee_scolaire=annee,
        tarif=tarif,
        montant_du=tarif.montant_total,
        date_limite=date(2025, 3, 31),
    )

    # Simule différents états de paiement
    scenario = random.random()
    if scenario < 0.35:
        # Soldé : paiement complet
        Paiement.objects.create(
            frais=frais,
            montant=tarif.montant_total,
            mode_paiement=random.choice(['especes', 'mobile', 'virement']),
            date_paiement=date(2024, 10, random.randint(1, 30)),
        )
    elif scenario < 0.65:
        # Partiel : 2 tranches payées
        tranche = tarif.montant_total / 3
        for mois in [10, 1]:
            Paiement.objects.create(
                frais=frais,
                montant=tranche,
                mode_paiement='especes',
                date_paiement=date(2024 if mois == 10 else 2025, mois, random.randint(1, 28)),
            )
    elif scenario < 0.80:
        # 1 seule tranche
        Paiement.objects.create(
            frais=frais,
            montant=tarif.montant_total / 3,
            mode_paiement='mobile',
            date_paiement=date(2024, 10, random.randint(1, 30)),
        )
    # else : non payé (20% des élèves)

    nb_frais += 1

ok(f"{nb_frais} comptes de scolarité créés avec paiements variés")


# ============================================================
#  ÉTAPE 13 : PÉRIODES (Trimestres)
# ============================================================
sep("PÉRIODES SCOLAIRES")

periodes_data = [
    (1, date(2024, 10, 1),  date(2025, 1, 3),  True,  False),
    (2, date(2025, 1, 6),  date(2025, 3, 28), False, False),
    (3, date(2025, 4, 7),  date(2025, 6, 27), False, False),
]

periodes = {}
for numero, debut, fin, active, publie in periodes_data:
    p = Periode.objects.create(
        annee_scolaire=annee,
        type_periode='trimestre',
        numero=numero,
        date_debut=debut,
        date_fin=fin,
        est_active=active,
        bulletins_publies=publie,
    )
    periodes[numero] = p
    ok(f"Trimestre {numero} : {debut.strftime('%d/%m/%Y')} → {fin.strftime('%d/%m/%Y')}"
       f" {'(actif)' if active else ''}")


# ============================================================
#  ÉTAPE 14 : NOTES (1er trimestre)
# ============================================================
sep("NOTES DU 1ER TRIMESTRE")

periode1 = periodes[1]
# Matières principales à noter
matieres_notes = ['MATH', 'PC', 'SVT', 'FR', 'HG', 'ANG', 'PHILO', 'EPS']

notes_creees = 0
for insc in all_inscriptions:
    eleve = insc.eleve
    classe = insc.classe

    for code_mat in matieres_notes:
        if code_mat not in matieres:
            continue
        matiere = matieres[code_mat]

        # Niveau moyen de l'élève (variable entre élèves)
        niveau_eleve = random.gauss(12, 3)
        niveau_eleve = max(4, min(19, niveau_eleve))

        # Contrôle 1
        Note.objects.create(
            eleve=eleve,
            matiere=matiere,
            periode=periode1,
            classe=classe,
            valeur=round(max(0, min(20, random.gauss(niveau_eleve, 2))), 2),
            note_sur=20,
            coefficient=1,
            type_evaluation='controle',
            date_evaluation=date(2024, 11, random.randint(1, 30)),
        )

        # Contrôle 2
        Note.objects.create(
            eleve=eleve,
            matiere=matiere,
            periode=periode1,
            classe=classe,
            valeur=round(max(0, min(20, random.gauss(niveau_eleve, 2))), 2),
            note_sur=20,
            coefficient=1,
            type_evaluation='controle',
            date_evaluation=date(2024, 12, random.randint(1, 20)),
        )

        # Composition (poids double)
        Note.objects.create(
            eleve=eleve,
            matiere=matiere,
            periode=periode1,
            classe=classe,
            valeur=round(max(0, min(20, random.gauss(niveau_eleve, 1.5))), 2),
            note_sur=20,
            coefficient=2,
            type_evaluation='composition',
            date_evaluation=date(2025, 1, random.randint(2, 3)),
        )

        notes_creees += 3

ok(f"{notes_creees} notes créées pour {len(all_inscriptions)} élèves")


# ============================================================
#  ÉTAPE 15 : PRÉSENCES (30 derniers jours)
# ============================================================
sep("FEUILLES DE PRÉSENCE (30 jours)")

today    = timezone.now().date()
user_admin = User.objects.filter(is_superuser=True).first()

feuilles_creees = 0
for nb_jours_avant in range(25, 0, -1):
    jour_cours = today - timedelta(days=nb_jours_avant)
    # Skip weekend
    if jour_cours.weekday() >= 5:
        continue

    for cle, classe in list(classes.items())[:3]:  # 3 premières classes seulement
        ens = random.choice(enseignants)
        feuille = FeuillePresence.objects.create(
            classe=classe,
            enseignant=ens,
            annee_scolaire=annee,
            date=jour_cours,
            statut='validee',
            saisie_par=user_admin,
        )

        # Génère les lignes de présence
        inscriptions_classe = Inscription.objects.filter(
            classe=classe, annee_scolaire=annee, actif=True
        ).select_related('eleve')

        for insc in inscriptions_classe:
            alea = random.random()
            if alea < 0.85:
                statut = 'present'
            elif alea < 0.93:
                statut = 'absent'
            elif alea < 0.97:
                statut = 'retard'
            else:
                statut = 'absent_justifie'

            LignePresence.objects.create(
                feuille=feuille,
                eleve=insc.eleve,
                statut=statut,
                minutes_retard=random.randint(5, 30) if statut == 'retard' else 0,
            )

        feuilles_creees += 1

ok(f"{feuilles_creees} feuilles de présence créées")


# ============================================================
#  ÉTAPE 16 : RUBRIQUES DE PAIE
# ============================================================
sep("RUBRIQUES DE PAIE")

rubriques_paie = [
    ("PRIME_ANC",     "Prime d'ancienneté",           "gain",    "formule", 0,     2.00, 10),
    ("IND_LOGEMENT",  "Indemnité de logement",         "gain",    "fixe",    15000, 0,    20),
    ("IND_TRANSPORT", "Indemnité de transport",        "gain",    "fixe",    10000, 0,    30),
    ("HEURES_SUP",    "Heures supplémentaires",        "gain",    "formule", 0,     0,    50),
    ("RET_CNSS",      "Cotisation CNSS (5,5%)",        "retenue", "formule", 0,     5.50, 90),
    ("RET_ABSENCE",   "Retenue absences non justifiées","retenue","formule", 0,     0,    95),
]

for code, nom, type_r, mode, montant, taux, ordre in rubriques_paie:
    RubriquePaie.objects.get_or_create(
        code=code,
        defaults=dict(
            nom=nom,
            type_rubrique=type_r,
            mode_calcul=mode,
            montant_fixe=Decimal(str(montant)),
            taux_pourcentage=Decimal(str(taux)),
            ordre_affichage=ordre,
            est_active=True,
        )
    )
    ok(f"Rubrique : {nom}")


# ============================================================
#  ÉTAPE 17 : BULLETINS DE SALAIRE (mois courant)
# ============================================================
sep("BULLETINS DE SALAIRE")

from apps.paie.calculs import generer_bulletin as generer_bulletin_salaire

mois_actuel = today.month
annee_actuelle = today.year
bulletins_salaire = 0

for ens in enseignants:
    try:
        generer_bulletin_salaire(
            agent=ens,
            mois=mois_actuel,
            annee=annee_actuelle,
            annee_scolaire=annee,
            est_enseignant=True,
            user=user_admin,
        )
        bulletins_salaire += 1
    except Exception as e:
        info(f"Erreur bulletin {ens.nom_complet} : {e}")

for agent in personnel_admin:
    try:
        generer_bulletin_salaire(
            agent=agent,
            mois=mois_actuel,
            annee=annee_actuelle,
            annee_scolaire=annee,
            est_enseignant=False,
            user=user_admin,
        )
        bulletins_salaire += 1
    except Exception as e:
        info(f"Erreur bulletin {agent.nom_complet} : {e}")

ok(f"{bulletins_salaire} bulletins de salaire générés")


# ============================================================
#  ÉTAPE 18 : EMPLOI DU TEMPS (Terminale D)
# ============================================================
sep("EMPLOI DU TEMPS (Terminale D)")

classe_tle_d = classes.get("TLE_D")
if classe_tle_d:
    # Programme de la semaine pour Terminale D
    edt_data = [
        # (jour, horaire, matiere_code, enseignant_idx, salle)
        (1, "Créneau 1", "MATH",  0, "Salle A1"),
        (1, "Créneau 2", "FR",    3, "Salle A1"),
        (1, "Créneau 3", "HG",    4, "Salle A1"),
        (1, "Créneau 4", "ANG",   5, "Salle A1"),
        (2, "Créneau 1", "PC",    1, "Laboratoire PC"),
        (2, "Créneau 2", "SVT",   2, "Laboratoire SVT"),
        (2, "Créneau 3", "PHILO", 6, "Salle A2"),
        (2, "Créneau 4", "MATH",  0, "Salle A2"),
        (3, "Créneau 1", "FR",    3, "Salle A1"),
        (3, "Créneau 2", "ANG",   5, "Salle A1"),
        (3, "Créneau 3", "HG",    4, "Salle A1"),
        (4, "Créneau 1", "MATH",  0, "Salle A1"),
        (4, "Créneau 2", "PC",    1, "Salle A1"),
        (4, "Créneau 3", "SVT",   2, "Salle A1"),
        (4, "Créneau 4", "PHILO", 6, "Salle A2"),
        (5, "Créneau 1", "FR",    3, "Salle A2"),
        (5, "Créneau 2", "MATH",  0, "Salle A2"),
        (5, "Créneau 3", "ANG",   5, "Salle A2"),
        (5, "Créneau 4", "EPS",   7, "Terrain de sport"),
        (6, "Créneau 1", "HG",    4, "Salle B1"),
        (6, "Créneau 2", "PHILO", 6, "Salle B1"),
    ]

    creneaux_crees = 0
    for jour, horaire_nom, mat_code, ens_idx, salle_nom in edt_data:
        try:
            Creneau.objects.create(
                annee_scolaire=annee,
                classe=classe_tle_d,
                matiere=matieres[mat_code],
                enseignant=enseignants[ens_idx],
                salle=salles.get(salle_nom),
                creneau_horaire=horaires[horaire_nom],
                jour=jour,
                est_actif=True,
            )
            creneaux_crees += 1
        except Exception as e:
            info(f"Créneau ignoré (conflit) : {e}")

    ok(f"{creneaux_crees} créneaux créés pour Terminale D")


# ============================================================
#  ÉTAPE 19 : ANNONCES DE COMMUNICATION
# ============================================================
sep("ANNONCES")

auteur_admin = User.objects.filter(is_superuser=True).first()

annonces_data = [
    ("Rentrée des classes 2024-2025",
     "Les cours reprennent le mardi 1er octobre 2024. Tous les élèves sont priés d'être présents dès 7h30 avec leurs fournitures scolaires. Les parents sont invités à la réunion de rentrée le samedi 5 octobre à 9h.",
     "general", "tous", True, True),

    ("Calendrier des compositions du 1er trimestre",
     "Les compositions du premier trimestre auront lieu du 6 au 10 janvier 2025. Les élèves sont invités à réviser leurs cours. Aucune absence ne sera tolérée sauf cas de force majeure justifié.",
     "pedagogique", "eleves", True, False),

    ("Réunion des parents d'élèves",
     "Une réunion des parents d'élèves est prévue le samedi 16 novembre 2024 à 9h00 dans la cour principale du lycée. La présence de tous les parents est fortement souhaitée.",
     "administrative", "parents", True, False),

    ("Résultats des compositions affichés",
     "Les résultats des compositions du 1er trimestre sont disponibles auprès du secrétariat. Les bulletins seront distribués lors de la remise officielle prévue le 15 janvier 2025.",
     "pedagogique", "tous", True, False),

    ("URGENT : Grève des transports",
     "Suite à la grève des transporteurs, les cours sont maintenus. Les élèves résidant loin du lycée sont priés de contacter l'administration pour toute disposition particulière.",
     "urgent", "tous", True, True),
]

for titre, contenu, cat, dest, publiee, epinglee in annonces_data:
    Annonce.objects.create(
        titre=titre,
        contenu=contenu,
        categorie=cat,
        destinataires=dest,
        auteur=auteur_admin,
        est_publiee=publiee,
        est_epinglee=epinglee,
        date_publication=timezone.now() - timedelta(days=random.randint(0, 30)),
    )

ok(f"{len(annonces_data)} annonces créées")


# ============================================================
#  RÉSUMÉ FINAL
# ============================================================
sep("✅ GÉNÉRATION TERMINÉE AVEC SUCCÈS")

print(f"""
  DONNÉES CRÉÉES :
  ─────────────────────────────────────────
  🏫 Lycée          : {Lycee.objects.count()}
  📅 Années scol.   : {AnneeScolaire.objects.count()}
  🎓 Niveaux        : {Niveau.objects.count()}
  🏛  Classes        : {Classe.objects.count()}
  📚 Matières        : {Matiere.objects.count()}
  🏠 Salles          : {Salle.objects.count()}
  🕐 Horaires        : {CreneauHoraire.objects.count()}
  📆 Créneaux EDT    : {Creneau.objects.count()}
  👨‍🏫 Enseignants    : {Enseignant.objects.count()}
  👔 Personnel admin : {PersonnelAdmin.objects.count()}
  🎒 Élèves          : {Eleve.objects.count()}
  📝 Inscriptions    : {Inscription.objects.count()}
  📓 Notes           : {Note.objects.count()}
  📋 Feuilles prés.  : {FeuillePresence.objects.count()}
  💰 Frais scolarité : {FraisScolarite.objects.count()}
  🧾 Paiements       : {Paiement.objects.count()}
  💵 Bulletins paie  : {BulletinSalaire.objects.count()}
  📢 Annonces        : {Annonce.objects.count()}
  ─────────────────────────────────────────

  COMPTES CRÉÉS (mot de passe : Lycee2024!) :
  ─────────────────────────────────────────
  Rôle Administrateur : votre compte superuser existant
  Enseignants         : voir liste ci-dessus
  Personnel admin     : adm.* (censeur, secrétaire, surveillant)

  ACCÈS :
  http://127.0.0.1:8000/          → Tableau de bord
  http://127.0.0.1:8000/admin/    → Administration Django
  http://127.0.0.1:8000/login/    → Connexion
""")
