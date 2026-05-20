"""
apps/eleves/management/commands/importer_enseignants.py

Commande Django pour importer la liste des enseignants.

UTILISATION :
    python manage.py importer_enseignants
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from datetime import date
import random


class Command(BaseCommand):
    help = "Importe la liste des 24 enseignants du lycee"

    # ── Liste complète des enseignants ──────────────────────
    # Format : (NOM, Prenom(s), sexe)
    # Sexe deduict des prenoms
    ENSEIGNANTS = [
        # -- Groupe 1 --
        ("OUBDA",       "Serge Armel",                  "M"),
        ("KABORE",      "Christiane",                   "F"),
        ("MEVI",        "Jacques Christian",             "M"),
        ("YANOGO",      "Aime Benjamin",                "M"),
        ("MEVI YABRE",  "Alidjatou",                    "F"),
        ("KOALGA",      "Wend-Manegre Etienne",         "M"),
        ("COMPAORE",    "Ratba",                        "M"),
        ("OUEDRAOGO",   "Issaka",                       "M"),
        ("OUEDRAOGO",   "Saidou",                       "M"),
        ("OUEDRAOGO",   "Hamado",                       "M"),
        ("TARNAGDA",    "Aly Donald",                   "M"),
        ("YOUL SAWADOGO","Wendinmete Armel A.",          "M"),
        ("ILBOUDO",     "Alassane",                     "M"),
        ("LAMIEN",      "Siamou",                       "M"),
        ("OUEDRAOGO",   "Tingboumbou Yanne D.",          "F"),
        # -- Groupe 2 --
        ("POUABIDJE",   "Tonguikati Lucie",              "F"),
        ("SEBGO",       "Benewende Rodrigue",            "M"),
        ("ROMBA",       "Salifou",                      "M"),
        ("SAKANA",      "Ousmane",                      "M"),
        ("ILBOUDO",     "Joseph",                       "M"),
        ("PACMOGDA",    "Saidou",                       "M"),
        ("KONDITAMDE",  "Bernard",                      "M"),
        ("ZOUNGRANA",   "B. Charles Placides",           "M"),
        ("DOLI",        "Sansan Roland",                 "M"),
    ]

    SPECIALITES = [
        "Mathematiques", "Physique-Chimie",
        "Sciences de la Vie et de la Terre", "Francais",
        "Histoire-Geographie", "Anglais", "Philosophie",
        "Education Physique et Sportive", "Informatique",
        "Education Civique et Morale",
    ]

    def telephone_bf(self):
        prefixes = ["70", "71", "72", "73", "74", "75", "76", "77", "60", "65"]
        p = random.choice(prefixes)
        n = "".join([str(random.randint(0, 9)) for _ in range(6)])
        return f"{p} {n[:2]} {n[2:4]} {n[4:]}"

    def handle(self, *args, **options):
        from apps.core.models import User
        from apps.personnel.models import Enseignant, Categorie, Contrat

        self.stdout.write("\n" + "="*60)
        self.stdout.write("  IMPORTATION DES ENSEIGNANTS")
        self.stdout.write("="*60)

        # Categorie par defaut
        categorie, _ = Categorie.objects.get_or_create(
            nom="Professeur Certifie",
            defaults={
                "type_personnel":        "enseignant",
                "salaire_base":          180000,
                "heures_reglementaires": 18,
            }
        )
        self.stdout.write(f"  Categorie : {categorie.nom}")
        self.stdout.write("-"*60)

        crees   = 0
        ignores = 0
        erreurs = []

        for nom, prenom, sexe in self.ENSEIGNANTS:

            # Username : premiere lettre prenom + point + nom en minuscules
            # Ex: OUBDA Serge Armel → s.oubda
            premier_prenom = prenom.split()[0].lower()
            # Supprime les caracteres speciaux pour le username
            nom_clean = (nom.lower()
                         .replace(' ', '_')
                         .replace('/', '_')
                         .replace('-', '_')
                         .replace('.', ''))
            prenom_clean = premier_prenom.replace('.', '').replace('-', '')
            base_username = f"{prenom_clean[0]}.{nom_clean}"

            # Verifie si l'enseignant existe deja
            if Enseignant.objects.filter(
                user__last_name__iexact=nom.split()[0]
            ).exists():
                # Verifie par prenom aussi
                if Enseignant.objects.filter(
                    user__last_name__iexact=nom.split()[0],
                    user__first_name__iexact=prenom.split()[0]
                ).exists():
                    self.stdout.write(f"  - {nom} {prenom} — deja existant, ignore")
                    ignores += 1
                    continue

            try:
                # Username unique
                username = base_username
                compteur = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{compteur}"
                    compteur += 1

                # Compte User
                user = User.objects.create(
                    username=username,
                    first_name=prenom,
                    last_name=nom,
                    email=f"{username}@lycee.bf",
                    telephone=self.telephone_bf(),
                    role='enseignant',
                    password=make_password('Lycee2024!'),
                )

                # Profil Enseignant
                specialite = random.choice(self.SPECIALITES)
                annee_service = date.today().year - random.randint(2, 15)

                enseignant = Enseignant.objects.create(
                    user=user,
                    categorie=categorie,
                    specialite=specialite,
                    diplome=random.choice(['licence', 'master', 'capes']),
                    heures_semaine=random.choice([18, 18, 18, 20, 22]),
                    date_prise_service=date(annee_service, 10, 1),
                    date_naissance=date(
                        date.today().year - random.randint(28, 52),
                        random.randint(1, 12),
                        random.randint(1, 28)
                    ),
                    banque=random.choice([
                        "Banque Atlantique BF",
                        "BICIA-B",
                        "Coris Bank",
                        "UBA Burkina",
                        "SGBB",
                    ]),
                    numero_compte=f"BF{random.randint(10000000, 99999999)}",
                )

                # Contrat
                Contrat.objects.create(
                    enseignant=enseignant,
                    type_contrat=random.choice(['cdi', 'cdd', 'fonctionnaire']),
                    date_debut=date(annee_service, 10, 1),
                    salaire_contractuel=categorie.salaire_base,
                    statut='actif',
                )

                crees += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  #{crees:02d} {nom} {prenom}"
                        f" — login: {username} | {specialite}"
                    )
                )

            except Exception as e:
                erreurs.append(f"{nom} {prenom} : {e}")
                self.stdout.write(
                    self.style.ERROR(f"  ✗ {nom} {prenom} — ERREUR: {e}")
                )

        # Resume
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS(f"  Enseignants crees   : {crees}"))
        self.stdout.write(f"  Ignores (existants) : {ignores}")
        self.stdout.write(f"  Erreurs             : {len(erreurs)}")
        self.stdout.write(
            f"  Total enseignants   : {Enseignant.objects.count()}"
        )
        self.stdout.write("="*60)
        self.stdout.write("\n  Mot de passe de tous les comptes : Lycee2024!")
        self.stdout.write(
            "\n  Voir les enseignants : "
            "http://127.0.0.1:8000/personnel/enseignants/"
        )
        self.stdout.write(
            "  Modifier les specialites dans l'admin : "
            "http://127.0.0.1:8000/admin/personnel/enseignant/"
        )

        if erreurs:
            self.stdout.write("\n  ERREURS :")
            for e in erreurs:
                self.stderr.write(f"    ✗ {e}")
