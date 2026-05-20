"""
apps/eleves/management/commands/generer_donnees.py

Commande Django complète de génération de données de simulation.
S'adapte automatiquement à l'année scolaire active.

UTILISATION :
    python manage.py generer_donnees              # Génère tout
    python manage.py generer_donnees --reset      # Efface et régénère
    python manage.py generer_donnees --section eleves   # Une section seulement

SECTIONS DISPONIBLES :
    lycee, annee, niveaux, matieres, salles, horaires, categories,
    enseignants, admin, classes, eleves, inscriptions, scolarite,
    periodes, notes, presences, paie, annonces, examens, discipline
"""

import random
from datetime import date, timedelta, time
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.utils import timezone


# ── Données burkinabè ─────────────────────────────────────
NOMS = [
    "KABORE", "OUEDRAOGO", "SAWADOGO", "TRAORE", "COMPAORE",
    "ZONGO", "BELEM", "TAPSOBA", "SANKARA", "DIALLO",
    "COULIBALY", "NIKIEMA", "YAMEOGO", "BASSOLE", "SOME",
    "GUIGMA", "BADINI", "ZAGRE", "LANKOANDE", "DABIRÉ",
    "HIEN", "PALE", "BARRY", "ZOUNGRANA", "NANA",
]
PRENOMS_M = [
    "Ablasse", "Adama", "Boureima", "Cheick", "Dramane",
    "Hamidou", "Idrissa", "Karim", "Moussa", "Noufou",
    "Oumarou", "Rasmane", "Seydou", "Zakaria", "Aristide",
    "Daouda", "Edouard", "Flavien", "Guillaume", "Valentin",
]
PRENOMS_F = [
    "Aissata", "Aminata", "Bintou", "Clarisse", "Fatoumata",
    "Grace", "Inès", "Josephine", "Kadiatou", "Mariama",
    "Nathalie", "Odette", "Pascaline", "Raissa", "Salimata",
    "Therese", "Alice", "Beatrice", "Corine", "Delphine",
]
LIEUX = [
    "Ouagadougou", "Bobo-Dioulasso", "Koudougou",
    "Banfora", "Ouahigouya", "Dedougou", "Fada NGourma",
]
PROFESSIONS = [
    "Commercant(e)", "Fonctionnaire", "Enseignant(e)",
    "Agriculteur", "Chauffeur", "Artisan", "Infirmier(ere)",
    "Agent de securite", "Militaire", "Sans emploi",
]
BANQUES = [
    "Banque Atlantique BF", "BICIA-B", "Coris Bank",
    "UBA Burkina", "SGBB",
]


def tel():
    p = random.choice(["70","71","72","73","74","75","76","77","60","65"])
    n = "".join([str(random.randint(0,9)) for _ in range(6)])
    return f"{p} {n[:2]} {n[2:4]} {n[4:]}"

def ddn_lyceen():
    y = date.today().year - random.randint(14, 21)
    return date(y, random.randint(1,12), random.randint(1,28))

def ddn_adulte():
    y = date.today().year - random.randint(28, 55)
    return date(y, random.randint(1,12), random.randint(1,28))


class Command(BaseCommand):
    help = "Génère des données de simulation complètes"

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Efface les données existantes avant de générer')
        parser.add_argument('--section', type=str, default='tout',
                            help='Section à générer (tout par défaut)')

    def ok(self, msg):
        self.stdout.write(self.style.SUCCESS(f"  ✓ {msg}"))

    def info(self, msg):
        self.stdout.write(f"  → {msg}")

    def sep(self, titre):
        self.stdout.write(f"\n{'='*55}\n  {titre}\n{'='*55}")

    def handle(self, *args, **options):
        from apps.core.models import AnneeScolaire, Lycee, User
        from apps.eleves.models import (
            Niveau, Classe, Eleve, Tuteur, Inscription, LienFamilial
        )
        from apps.personnel.models import Enseignant, PersonnelAdmin, Categorie, Contrat
        from apps.emploi_du_temps.models import Matiere, Salle, CreneauHoraire, Creneau
        from apps.presences.models import FeuillePresence, LignePresence
        from apps.notes.models import Periode, Note, Bulletin, LigneBulletin
        from apps.scolarite.models import TarifScolarite, FraisScolarite, Paiement
        from apps.paie.models import RubriquePaie, BulletinSalaire
        from apps.communication.models import Annonce

        section = options.get('section', 'tout')

        # ── Récupère l'année active ─────────────────────────
        annee = AnneeScolaire.get_active()
        if not annee:
            self.stderr.write("ERREUR : Aucune année scolaire active.")
            self.stderr.write("Lancez : python manage.py corriger_annee --activer 2024-2025")
            return

        self.sep(f"GÉNÉRATION DONNÉES — {annee.libelle}")
        self.info(f"Année active : {annee.libelle} ({annee.date_debut} → {annee.date_fin})")

        admin_user = User.objects.filter(is_superuser=True).first()

        # ── RESET optionnel ─────────────────────────────────
        if options['reset']:
            self.sep("NETTOYAGE")
            for model, nom in [
                (LignePresence, "Lignes présence"),
                (FeuillePresence, "Feuilles présence"),
                (Note, "Notes"),
                (LigneBulletin, "Lignes bulletin"),
                (Bulletin, "Bulletins"),
                (Periode, "Périodes"),
                (Paiement, "Paiements"),
                (FraisScolarite, "Frais scolarité"),
                (BulletinSalaire, "Bulletins salaire"),
                (Creneau, "Créneaux EDT"),
                (Inscription, "Inscriptions"),
            ]:
                try:
                    n = model.objects.filter(
                        **{self._get_annee_field(model): annee}
                    ).count()
                    model.objects.filter(
                        **{self._get_annee_field(model): annee}
                    ).delete()
                    self.ok(f"{nom} : {n} supprimé(s)")
                except Exception:
                    model.objects.all().delete()
                    self.ok(f"{nom} : supprimés")

        # ── NIVEAUX ─────────────────────────────────────────
        if section in ('tout', 'niveaux'):
            self.sep("NIVEAUX")
            niveaux_data = [
                ("6EME", 1), ("5EME", 2), ("4EME", 3), ("3EME", 4),
                ("2NDE", 5), ("1ERE", 6), ("TLE", 7),
            ]
            niveaux = {}
            for nom, ordre in niveaux_data:
                n, _ = Niveau.objects.get_or_create(
                    nom=nom, defaults={'ordre': ordre}
                )
                niveaux[nom] = n
            self.ok(f"{len(niveaux)} niveaux configurés")
        else:
            niveaux = {n.nom: n for n in Niveau.objects.all()}

        # ── MATIÈRES ────────────────────────────────────────
        if section in ('tout', 'matieres'):
            self.sep("MATIÈRES")
            matieres_data = [
                ("Mathematiques",                  "MATH",  "#3498db", 5),
                ("Physique-Chimie",                "PC",    "#9b59b6", 4),
                ("Sciences de la Vie et de la Terre","SVT", "#2ecc71", 4),
                ("Francais",                       "FR",    "#e74c3c", 4),
                ("Histoire-Geographie",            "HG",    "#f39c12", 3),
                ("Anglais",                        "ANG",   "#1abc9c", 3),
                ("Philosophie",                    "PHILO", "#e67e22", 3),
                ("Education Physique et Sportive", "EPS",   "#27ae60", 2),
                ("Informatique",                   "INFO",  "#2980b9", 2),
            ]
            matieres = {}
            for nom, code, couleur, coeff in matieres_data:
                m, _ = Matiere.objects.get_or_create(
                    code=code,
                    defaults={'nom': nom, 'couleur': couleur, 'coefficient': coeff}
                )
                matieres[code] = m
            self.ok(f"{len(matieres)} matières configurées")
        else:
            matieres = {m.code: m for m in Matiere.objects.all()}

        # ── SALLES ──────────────────────────────────────────
        if section in ('tout', 'salles'):
            self.sep("SALLES")
            salles_data = [
                ("Salle A1", "classe", 65), ("Salle A2", "classe", 65),
                ("Salle B1", "classe", 60), ("Salle B2", "classe", 60),
                ("Laboratoire SVT", "labo", 40),
                ("Laboratoire PC",  "labo", 40),
                ("Terrain de sport", "sport", 200),
            ]
            salles = {}
            for nom, type_s, cap in salles_data:
                s, _ = Salle.objects.get_or_create(
                    nom=nom, defaults={'type_salle': type_s, 'capacite': cap}
                )
                salles[nom] = s
            self.ok(f"{len(salles)} salles configurées")
        else:
            salles = {s.nom: s for s in Salle.objects.all()}

        # ── HORAIRES ────────────────────────────────────────
        if section in ('tout', 'horaires'):
            self.sep("CRÉNEAUX HORAIRES")
            horaires_data = [
                ("C1", time(7,30),  time(9,30),  1),
                ("C2", time(9,30),  time(11,30), 2),
                ("C3", time(12,30), time(14,30), 3),
                ("C4", time(14,30), time(16,30), 4),
                ("C5", time(16,30), time(18,0),  5),
            ]
            horaires = {}
            for nom, debut, fin, ordre in horaires_data:
                h, _ = CreneauHoraire.objects.get_or_create(
                    nom=nom,
                    defaults={'heure_debut': debut, 'heure_fin': fin, 'ordre': ordre}
                )
                horaires[nom] = h
            self.ok(f"{len(horaires)} horaires configurés")
        else:
            horaires = {h.nom: h for h in CreneauHoraire.objects.all()}

        # ── CATÉGORIES ──────────────────────────────────────
        if section in ('tout', 'categories'):
            self.sep("CATÉGORIES")
            cats_data = [
                ("Professeur Certifie",  "enseignant",   180000, 18),
                ("Professeur BEPC",      "enseignant",   120000, 20),
                ("Vacataire",            "enseignant",    80000, 18),
                ("Direction",            "administratif",250000, 40),
                ("Secretariat",          "administratif",120000, 40),
                ("Surveillance",         "administratif",100000, 40),
                ("Agent entretien",      "administratif", 80000, 40),
            ]
            cats = {}
            for nom, type_p, salaire, heures in cats_data:
                c, _ = Categorie.objects.get_or_create(
                    nom=nom,
                    defaults={
                        'type_personnel': type_p,
                        'salaire_base': Decimal(str(salaire)),
                        'heures_reglementaires': heures,
                    }
                )
                cats[nom] = c
            self.ok(f"{len(cats)} catégories configurées")
        else:
            cats = {c.nom: c for c in Categorie.objects.all()}

        # ── ENSEIGNANTS ─────────────────────────────────────
        if section in ('tout', 'enseignants'):
            self.sep("ENSEIGNANTS")
            specialites = list(matieres.keys()) if matieres else ["MATH","FR","PC","SVT","HG","ANG"]
            ens_crees = 0
            enseignants = list(Enseignant.objects.all())

            if Enseignant.objects.count() < 8:
                cat_ens = cats.get("Professeur Certifie") or Categorie.objects.filter(type_personnel='enseignant').first()
                for i in range(8):
                    nom    = random.choice(NOMS)
                    prenom = random.choice(PRENOMS_M + PRENOMS_F)
                    sexe   = 'M' if prenom in PRENOMS_M else 'F'
                    username = f"ens{i+1}.{nom.lower()[:6]}"

                    if User.objects.filter(username=username).exists():
                        enseignants.append(Enseignant.objects.filter(user__username=username).first())
                        continue

                    user = User.objects.create(
                        username=username,
                        first_name=prenom,
                        last_name=nom,
                        email=f"{username}@lycee.bf",
                        telephone=tel(),
                        role='enseignant',
                        password=make_password('Lycee2024!'),
                    )
                    annee_service = date.today().year - random.randint(2, 15)
                    ens = Enseignant.objects.create(
                        user=user,
                        categorie=cat_ens,
                        specialite=random.choice(specialites),
                        heures_semaine=18,
                        date_prise_service=date(annee_service, 10, 1),
                        banque=random.choice(BANQUES),
                        numero_compte=f"BF{random.randint(10000000,99999999)}",
                    )
                    Contrat.objects.create(
                        enseignant=ens,
                        type_contrat='cdi',
                        date_debut=date(annee_service, 10, 1),
                        salaire_contractuel=cat_ens.salaire_base,
                        statut='actif',
                    )
                    enseignants.append(ens)
                    ens_crees += 1

            self.ok(f"{len(enseignants)} enseignants disponibles ({ens_crees} créés)")

        else:
            enseignants = list(Enseignant.objects.all())

        # ── CLASSES ─────────────────────────────────────────
        if section in ('tout', 'classes'):
            self.sep("CLASSES")
            classes_data = [
                ("TLE",  "D", 60),
                ("TLE",  "A", 60),
                ("1ERE", "C", 65),
                ("2NDE", "A", 65),
                ("3EME", "B", 65),
                ("4EME", "A", 65),
                ("5EME", "A", 65),
                ("6EME", "A", 70),
            ]
            classes = {}
            for niv_code, lettre, effectif in classes_data:
                niveau = niveaux.get(niv_code)
                if not niveau:
                    continue
                prof = random.choice(enseignants) if enseignants else None
                c, cree = Classe.objects.get_or_create(
                    niveau=niveau,
                    lettre=lettre,
                    annee_scolaire=annee,
                    defaults={
                        'effectif_max': effectif,
                        'professeur_principal': prof,
                    }
                )
                classes[f"{niv_code}_{lettre}"] = c
                if cree:
                    self.ok(f"Classe créée : {c}")
                else:
                    self.info(f"Classe existante : {c}")
        else:
            classes = {f"{c.niveau.nom}_{c.lettre}": c
                       for c in Classe.objects.filter(annee_scolaire=annee)}

        # ── ÉLÈVES + INSCRIPTIONS ───────────────────────────
        if section in ('tout', 'eleves', 'inscriptions'):
            self.sep("ÉLÈVES (10 par classe)")
            total_eleves = 0
            total_inscrits = 0

            for cle, classe in classes.items():
                nb_existants = Inscription.objects.filter(
                    classe=classe, annee_scolaire=annee, actif=True
                ).count()

                if nb_existants >= 10:
                    self.info(f"{classe} : {nb_existants} élèves déjà inscrits")
                    total_inscrits += nb_existants
                    continue

                for i in range(10 - nb_existants):
                    sexe   = 'M' if i < 5 else 'F'
                    nom    = random.choice(NOMS)
                    prenom = random.choice(PRENOMS_M if sexe == 'M' else PRENOMS_F)

                    eleve = Eleve.objects.create(
                        nom=nom,
                        prenom=prenom,
                        sexe=sexe,
                        date_naissance=ddn_lyceen(),
                        lieu_naissance=random.choice(LIEUX),
                        nationalite='Burkinabe',
                        statut='actif',
                    )

                    # Tuteur
                    tuteur = Tuteur.objects.create(
                        nom=nom,
                        prenom=random.choice(PRENOMS_F if sexe == 'M' else PRENOMS_M),
                        lien_parente=random.choice(['mere', 'pere']),
                        telephone=tel(),
                        adresse=f"Ouagadougou, Burkina Faso",
                        profession=random.choice(PROFESSIONS),
                    )
                    LienFamilial.objects.create(
                        eleve=eleve, tuteur=tuteur,
                        est_principal=True, peut_recuperer=True,
                    )

                    Inscription.objects.create(
                        eleve=eleve,
                        classe=classe,
                        annee_scolaire=annee,
                        date_inscription=annee.date_debut,
                        actif=True,
                        resultat='en_cours',
                    )
                    total_eleves += 1
                    total_inscrits += 1

            self.ok(f"{total_eleves} élèves créés — {total_inscrits} inscrits au total")

        # ── TARIFS + FRAIS DE SCOLARITÉ ─────────────────────
        if section in ('tout', 'scolarite'):
            self.sep("FRAIS DE SCOLARITÉ")
            tarifs_data = {
                "6EME": (45000, 5000),
                "5EME": (45000, 5000),
                "4EME": (50000, 5000),
                "3EME": (55000, 5000),
                "2NDE": (65000, 7500),
                "1ERE": (75000, 7500),
                "TLE":  (85000, 10000),
            }

            tarifs = {}
            for code, (montant, inscription) in tarifs_data.items():
                niveau = niveaux.get(code)
                if not niveau:
                    continue
                t, _ = TarifScolarite.objects.get_or_create(
                    annee_scolaire=annee,
                    niveau=niveau,
                    defaults={
                        'montant_total': Decimal(str(montant)),
                        'frais_inscription': Decimal(str(inscription)),
                        'nb_tranches': 3,
                    }
                )
                tarifs[code] = t

            self.ok(f"{len(tarifs)} tarifs configurés")

            # Frais pour chaque élève inscrit
            inscriptions = Inscription.objects.filter(
                annee_scolaire=annee, actif=True
            ).select_related('eleve', 'classe__niveau')

            frais_crees = paiem_crees = 0
            for insc in inscriptions:
                code  = insc.classe.niveau.nom
                tarif = tarifs.get(code)
                if not tarif:
                    continue

                frais, cree = FraisScolarite.objects.get_or_create(
                    eleve=insc.eleve,
                    annee_scolaire=annee,
                    defaults={
                        'tarif': tarif,
                        'montant_du': tarif.montant_total,
                        'statut': 'non_paye',
                    }
                )
                if cree:
                    frais_crees += 1

                # Simule différents états de paiement (si pas encore payé)
                if frais.montant_paye == 0:
                    scenario = random.random()
                    mois_debut = annee.date_debut.month
                    annee_debut = annee.date_debut.year

                    if scenario < 0.30:
                        # Soldé
                        Paiement.objects.create(
                            frais=frais,
                            montant=tarif.montant_total,
                            mode_paiement=random.choice(['especes','coris_money','mobile']),
                            date_paiement=date(annee_debut, mois_debut, random.randint(1,28)),
                        )
                        paiem_crees += 1
                    elif scenario < 0.60:
                        # 2 tranches payées
                        tranche = tarif.montant_total / 3
                        for mois_offset in [0, 3]:
                            mois = (mois_debut + mois_offset - 1) % 12 + 1
                            an = annee_debut + (1 if mois < mois_debut else 0)
                            Paiement.objects.create(
                                frais=frais,
                                montant=tranche,
                                mode_paiement=random.choice(['especes','coris_money']),
                                date_paiement=date(an, mois, random.randint(1,28)),
                            )
                        paiem_crees += 2
                    elif scenario < 0.75:
                        # 1 tranche
                        Paiement.objects.create(
                            frais=frais,
                            montant=tarif.montant_total / 3,
                            mode_paiement='especes',
                            date_paiement=date(annee_debut, mois_debut, random.randint(1,28)),
                        )
                        paiem_crees += 1
                    # 25% : non payé

            self.ok(f"{frais_crees} comptes scolarité créés, {paiem_crees} paiements simulés")

        # ── PÉRIODES ────────────────────────────────────────
        if section in ('tout', 'periodes'):
            self.sep("PÉRIODES SCOLAIRES")
            debut = annee.date_debut

            periodes_data = [
                (1, debut, debut + timedelta(days=95),  True,  False),
                (2, debut + timedelta(days=98),  debut + timedelta(days=185), False, False),
                (3, debut + timedelta(days=195), annee.date_fin, False, False),
            ]
            periodes = {}
            for num, d_debut, d_fin, active, publie in periodes_data:
                p, _ = Periode.objects.get_or_create(
                    annee_scolaire=annee,
                    numero=num,
                    defaults={
                        'type_periode': 'trimestre',
                        'date_debut': d_debut,
                        'date_fin': d_fin,
                        'est_active': active,
                        'bulletins_publies': publie,
                    }
                )
                periodes[num] = p
            self.ok(f"{len(periodes)} trimestres configurés")
        else:
            periodes = {p.numero: p for p in Periode.objects.filter(annee_scolaire=annee)}

        # ── NOTES ───────────────────────────────────────────
        if section in ('tout', 'notes') and periodes and matieres:
            self.sep("NOTES (1er trimestre)")
            p1 = periodes.get(1)
            if not p1:
                self.info("Pas de 1er trimestre trouvé, notes ignorées")
            else:
                codes_notes = ['MATH','PC','SVT','FR','HG','ANG','PHILO','EPS']
                notes_crees = 0
                inscriptions = Inscription.objects.filter(
                    annee_scolaire=annee, actif=True
                ).select_related('eleve', 'classe')[:80]  # Max 80 élèves

                for insc in inscriptions:
                    niveau_eleve = random.gauss(12, 3)
                    niveau_eleve = max(5, min(19, niveau_eleve))

                    for code in codes_notes:
                        mat = matieres.get(code)
                        if not mat:
                            continue

                        # Contrôle 1
                        Note.objects.get_or_create(
                            eleve=insc.eleve,
                            matiere=mat,
                            periode=p1,
                            classe=insc.classe,
                            type_evaluation='controle',
                            date_evaluation=p1.date_debut + timedelta(days=30),
                            defaults={
                                'valeur': round(max(0, min(20, random.gauss(niveau_eleve, 2))), 2),
                                'note_sur': 20,
                                'coefficient': 1,
                            }
                        )
                        # Contrôle 2
                        Note.objects.get_or_create(
                            eleve=insc.eleve,
                            matiere=mat,
                            periode=p1,
                            classe=insc.classe,
                            type_evaluation='controle',
                            date_evaluation=p1.date_debut + timedelta(days=60),
                            defaults={
                                'valeur': round(max(0, min(20, random.gauss(niveau_eleve, 2))), 2),
                                'note_sur': 20,
                                'coefficient': 1,
                            }
                        )
                        # Composition
                        Note.objects.get_or_create(
                            eleve=insc.eleve,
                            matiere=mat,
                            periode=p1,
                            classe=insc.classe,
                            type_evaluation='composition',
                            date_evaluation=p1.date_fin - timedelta(days=5),
                            defaults={
                                'valeur': round(max(0, min(20, random.gauss(niveau_eleve, 1.5))), 2),
                                'note_sur': 20,
                                'coefficient': 2,
                            }
                        )
                        notes_crees += 3

                self.ok(f"{notes_crees} notes créées")

        # ── PRÉSENCES ───────────────────────────────────────
        if section in ('tout', 'presences') and enseignants:
            self.sep("FEUILLES DE PRÉSENCE (20 derniers jours ouvrables)")
            today = timezone.now().date()

            # Si aujourd'hui est hors de l'année scolaire, on utilise
            # les 20 derniers jours ouvrables DANS l'année scolaire
            if today < annee.date_debut or today > annee.date_fin:
                # Prend les jours autour du milieu du 1er trimestre
                debut_sim = annee.date_debut + timedelta(days=30)
                jours_sim = []
                j = debut_sim
                while len(jours_sim) < 20:
                    if j.weekday() < 5:  # lundi à vendredi
                        jours_sim.append(j)
                    j += timedelta(days=1)
                    if j > annee.date_fin:
                        break
            else:
                # Utilise les vrais 25 derniers jours
                jours_sim = []
                j = today
                while len(jours_sim) < 20:
                    j -= timedelta(days=1)
                    if j.weekday() < 5 and j >= annee.date_debut:
                        jours_sim.append(j)

            feuilles = 0
            classes_list = list(classes.values())[:4]

            for jour in jours_sim:
                for classe in classes_list:
                    if FeuillePresence.objects.filter(classe=classe, date=jour).exists():
                        continue

                    ens = random.choice(enseignants)
                    feuille = FeuillePresence.objects.create(
                        classe=classe,
                        enseignant=ens,
                        annee_scolaire=annee,
                        date=jour,
                        statut='validee',
                        saisie_par=admin_user,
                    )

                    inscrits = Inscription.objects.filter(
                        classe=classe, annee_scolaire=annee, actif=True
                    ).select_related('eleve')

                    from apps.presences.models import LignePresence
                    for insc in inscrits:
                        r = random.random()
                        statut = (
                            'present' if r < 0.85
                            else 'absent' if r < 0.93
                            else 'retard' if r < 0.97
                            else 'absent_justifie'
                        )
                        LignePresence.objects.create(
                            feuille=feuille,
                            eleve=insc.eleve,
                            statut=statut,
                            minutes_retard=random.randint(5, 30) if statut == 'retard' else 0,
                        )
                    feuilles += 1

            self.ok(f"{feuilles} feuilles de présence créées")

        # ── RUBRIQUES PAIE ──────────────────────────────────
        if section in ('tout', 'paie'):
            self.sep("RUBRIQUES DE PAIE")
            rubriques = [
                ("IND_LOG",  "Indemnité de logement",    "gain",    "fixe",    15000, 0,    20),
                ("IND_TRAN", "Indemnité de transport",   "gain",    "fixe",    10000, 0,    30),
                ("PRIME_ANC","Prime d'ancienneté",        "gain",    "formule", 0,     2.0,  10),
                ("RET_CNSS", "Cotisation CNSS (5,5%)",   "retenue", "formule", 0,     5.5,  90),
            ]
            for code, nom, type_r, mode, montant, taux, ordre in rubriques:
                RubriquePaie.objects.get_or_create(
                    code=code,
                    defaults={
                        'nom': nom, 'type_rubrique': type_r,
                        'mode_calcul': mode,
                        'montant_fixe': Decimal(str(montant)),
                        'taux_pourcentage': Decimal(str(taux)),
                        'ordre_affichage': ordre, 'est_active': True,
                    }
                )
            self.ok("Rubriques de paie configurées")

            # Bulletins de salaire
            from apps.paie.calculs import generer_bulletin
            mois = timezone.now().month
            an   = timezone.now().year
            bull_crees = 0
            for ens in enseignants[:8]:
                if not BulletinSalaire.objects.filter(
                    enseignant=ens, mois=mois, annee=an
                ).exists():
                    try:
                        generer_bulletin(ens, mois, an, annee, True, admin_user)
                        bull_crees += 1
                    except Exception as e:
                        self.info(f"Bulletin {ens} : {e}")
            self.ok(f"{bull_crees} bulletins de salaire générés")

        # ── EMPLOI DU TEMPS ─────────────────────────────────
        if section in ('tout', 'edt') and enseignants and horaires and matieres:
            self.sep("EMPLOI DU TEMPS")
            classe_tle = classes.get("TLE_D")
            if classe_tle:
                edt_data = [
                    (1, "C1", "MATH",  0), (1, "C2", "FR",   1),
                    (1, "C3", "HG",    2), (1, "C4", "ANG",  3),
                    (2, "C1", "PC",    1), (2, "C2", "SVT",  2),
                    (2, "C3", "PHILO", 4), (2, "C4", "MATH", 0),
                    (3, "C1", "FR",    1), (3, "C2", "ANG",  3),
                    (4, "C1", "MATH",  0), (4, "C2", "PC",   1),
                    (5, "C1", "FR",    1), (5, "C2", "MATH", 0),
                    (5, "C3", "ANG",   3), (5, "C4", "EPS",  5 % len(enseignants)),
                    (6, "C1", "HG",    2), (6, "C2", "PHILO", 4),
                ]
                crees = 0
                for jour, hor_nom, mat_code, ens_idx in edt_data:
                    hor = horaires.get(hor_nom)
                    mat = matieres.get(mat_code)
                    ens = enseignants[min(ens_idx, len(enseignants)-1)]
                    salle = list(salles.values())[0] if salles else None
                    if hor and mat:
                        _, c = Creneau.objects.get_or_create(
                            annee_scolaire=annee, classe=classe_tle,
                            matiere=mat, jour=jour, creneau_horaire=hor,
                            defaults={'enseignant': ens, 'salle': salle, 'est_actif': True}
                        )
                        if c:
                            crees += 1
                self.ok(f"{crees} créneaux EDT pour Terminale D")

        # ── ANNONCES ────────────────────────────────────────
        if section in ('tout', 'annonces') and admin_user:
            self.sep("ANNONCES")
            annonces_data = [
                ("Rentree des classes " + annee.libelle,
                 "Les cours reprennent le " + annee.date_debut.strftime('%d/%m/%Y') +
                 ". Tous les eleves sont pries d'etre presents des 7h30.",
                 "general", True, True),
                ("Calendrier des compositions du 1er trimestre",
                 "Les compositions auront lieu fin du premier trimestre. "
                 "Les eleves sont invites a reviser leurs cours.",
                 "pedagogique", True, False),
                ("Reunion des parents d'eleves",
                 "Une reunion des parents est prevue. La presence est fortement souhaitee.",
                 "administrative", True, False),
                ("Paiement des frais de scolarite",
                 "Nous rappelons aux parents que les frais de scolarite sont a regler "
                 "au plus tot. Plusieurs modes de paiement sont disponibles dont Coris Money.",
                 "administrative", True, True),
            ]
            nb = 0
            for titre, contenu, cat, publiee, epinglee in annonces_data:
                if not Annonce.objects.filter(titre=titre).exists():
                    Annonce.objects.create(
                        titre=titre, contenu=contenu,
                        categorie=cat, destinataires='tous',
                        auteur=admin_user,
                        est_publiee=publiee, est_epinglee=epinglee,
                        date_publication=timezone.now() - timedelta(days=random.randint(0, 20)),
                    )
                    nb += 1
            self.ok(f"{nb} annonces créées")

        # ── RÉSUMÉ FINAL ─────────────────────────────────────
        self.sep("✅ GÉNÉRATION TERMINÉE")

        from apps.eleves.models import Eleve, Inscription
        from apps.scolarite.models import FraisScolarite, Paiement
        from apps.notes.models import Note
        from apps.presences.models import FeuillePresence

        self.stdout.write(f"""
  RÉSUMÉ POUR L'ANNÉE {annee.libelle} :
  ─────────────────────────────────────────
  Élèves          : {Eleve.objects.count()}
  Inscriptions    : {Inscription.objects.filter(annee_scolaire=annee).count()}
  Classes         : {Classe.objects.filter(annee_scolaire=annee).count()}
  Enseignants     : {Enseignant.objects.count()}
  Frais scolarité : {FraisScolarite.objects.filter(annee_scolaire=annee).count()}
  Paiements       : {Paiement.objects.count()}
  Notes           : {Note.objects.count()}
  Feuilles prés.  : {FeuillePresence.objects.filter(annee_scolaire=annee).count()}
  Annonces        : {Annonce.objects.count()}
  ─────────────────────────────────────────

  COMPTES DISPONIBLES (mot de passe : Lycee2024!) :
  Superadmin    : votre compte existant
  Enseignants   : ens1.xxxxx, ens2.xxxxx...

  ACCÈS RAPIDES :
  http://127.0.0.1:8000/stats/         → Tableau de bord
  http://127.0.0.1:8000/scolarite/     → Frais & paiements
  http://127.0.0.1:8000/eleves/        → Liste des élèves
  http://127.0.0.1:8000/notes/         → Notes & bulletins
""")

    def _get_annee_field(self, model):
        """Retourne le champ lié à l'année scolaire pour un modèle"""
        fields = [f.name for f in model._meta.get_fields()]
        for f in ['annee_scolaire', 'periode__annee_scolaire']:
            if f.split('__')[0] in fields:
                return f
        return 'annee_scolaire'
