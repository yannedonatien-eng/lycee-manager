"""
apps/eleves/management/commands/importer_personnel_admin.py

Commande Django pour importer le personnel administratif.

UTILISATION :
    python manage.py importer_personnel_admin
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from datetime import date


class Command(BaseCommand):
    help = "Importe le personnel administratif du lycee"

    # ── Liste du personnel ───────────────────────────────────
    # Format : (NOM, Prenom, date_naissance JJ/MM/AAAA, poste, annees_service, sexe)
    PERSONNEL = [
        # Groupe 1
        ("KOUMBEMBA OUEDRAOGO", "Rosalie",                   "27/11/1964", "censeur",          39, "F"),
        ("YANOGO",              "Simone",                    "20/06/1973", "daf",               4,  "F"),
        ("OUEDRAOGO YAMEOGO",   "Celestine",                 "09/08/1971", "secretaire",        35, "F"),
        ("COMPAORE KOLOGO",     "Fassine-Wede",              "13/11/1994", "surveillant",       4,  "F"),
        ("YABRE SEBGO",         "Assumpta Christelle Kiswendsida", "23/09/1991", "surveillant", 2,  "F"),
        ("OUEDRAOGO KOUMBEMBA", "Euodia R.",                 "11/07/1993", "surveillant",       2,  "F"),
        ("KIEMTEGA",            "Sara Wendyam",              "28/11/1991", "surveillant",       12, "F"),
        ("OUEDRAOGO",           "Sylvain",                   "07/04/1989", "agent_entretien",   4,  "M"),
        ("ILBOUDO",             "Ousmane",                   "31/12/1985", "agent_entretien",   12, "M"),
        ("ILBOUDO",             "Moise",                     "31/12/1985", "agent_entretien",   12, "M"),
        ("DIPAMA",              "Marcel",                    "31/12/1980", "agent_entretien",   11, "M"),
        ("DA",                  "Simon",                     "31/12/1975", "agent_entretien",   16, "M"),
        ("COMPAORE ILBOUDO",    "Zarra",                     "27/09/1988", "agent_entretien",   14, "F"),
        ("OUEDRAOGO SAWADOGO",  "Monique",                   "26/08/1982", "agent_entretien",   13, "F"),
        ("COMPAORE TIENDREBEOGO","Lamoussa",                 "14/08/1986", "autre",             12, "F"),
        # Groupe 2
        ("KIENDREBEOGO ILBOUDO","Wenkinkonbo",               "31/12/1981", "autre",             7,  "F"),
        ("OUBDA KABORE",        "Naomie",                    "17/03/1982", "autre",             21, "F"),
        ("COMPAORE OUEDRAOGO",  "Pauline",                   "31/12/1990", "autre",             4,  "F"),
        ("COMPAORE KABRE",      "Mamounata",                 "11/02/1988", "autre",             3,  "F"),
    ]

    # Libellés affichables par poste
    POSTES_LABELS = {
        "censeur":          "Proviseure / Censeur",
        "daf":              "Intendante / DAF",
        "secretaire":       "Secretaire",
        "surveillant":      "Surveillant(e)",
        "agent_entretien":  "Agent d'entretien",
        "autre":            "Autre (cuisiniere, infirmiere, manoeuvre...)",
    }

    def telephone_bf(self):
        import random
        prefixes = ["70", "71", "72", "73", "74", "75", "76", "77", "60", "65"]
        p = __import__('random').choice(prefixes)
        n = "".join([str(__import__('random').randint(0, 9)) for _ in range(6)])
        return f"{p} {n[:2]} {n[2:4]} {n[4:]}"

    def parse_date(self, date_str):
        """Convertit JJ/MM/AAAA en date Python"""
        try:
            j, m, a = date_str.strip().split('/')
            return date(int(a), int(m), int(j))
        except Exception:
            return None

    def handle(self, *args, **options):
        import random
        from apps.core.models import User
        from apps.personnel.models import PersonnelAdmin, Categorie, Contrat

        self.stdout.write("\n" + "="*65)
        self.stdout.write("  IMPORTATION DU PERSONNEL ADMINISTRATIF")
        self.stdout.write("="*65)

        # Catégories par type de poste
        cats = {}
        for code, label, salaire in [
            ("censeur",         "Direction / Censure",     250000),
            ("daf",             "Administration / Intendance", 200000),
            ("secretaire",      "Secretariat",             120000),
            ("surveillant",     "Surveillance",            100000),
            ("agent_entretien", "Entretien / Service",      80000),
            ("autre",           "Personnel divers",         75000),
        ]:
            cat, _ = Categorie.objects.get_or_create(
                nom=label,
                defaults={
                    "type_personnel":        "administratif",
                    "salaire_base":          salaire,
                    "heures_reglementaires": 40,
                }
            )
            cats[code] = cat

        self.stdout.write(f"  {len(cats)} categories configurees")
        self.stdout.write("-"*65)

        crees   = 0
        ignores = 0
        erreurs = []

        for nom, prenom, ddn_str, poste, annees_service, sexe in self.PERSONNEL:

            # Vérifie si déjà existant
            nom_base = nom.split()[0]
            if PersonnelAdmin.objects.filter(
                user__last_name__icontains=nom_base,
                user__first_name__icontains=prenom.split()[0]
            ).exists():
                self.stdout.write(f"  - {nom} {prenom} — deja existant, ignore")
                ignores += 1
                continue

            try:
                # Username
                prenom_clean = (prenom.split()[0].lower()
                                .replace('-', '').replace('.', ''))
                nom_clean    = (nom.lower()
                                .replace(' ', '_').replace('/', '_')
                                .replace('-', '_').replace('.', ''))
                base_username = f"{prenom_clean[0]}.{nom_clean}"

                username = base_username
                compteur = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{compteur}"
                    compteur += 1

                # Role selon poste
                role_map = {
                    "censeur":    "censeur",
                    "daf":        "admin",
                    "secretaire": "admin",
                }
                role = role_map.get(poste, "admin")

                # Date de naissance
                ddn = self.parse_date(ddn_str)

                # Compte User
                user = User.objects.create(
                    username=username,
                    first_name=prenom,
                    last_name=nom,
                    email=f"{username}@lycee.bf",
                    telephone=self.telephone_bf(),
                    role=role,
                    password=make_password('Lycee2024!'),
                )

                # Date de prise de service estimée
                annee_service = date.today().year - annees_service
                date_service  = date(max(annee_service, 1990), 10, 1)

                # Profil PersonnelAdmin
                agent = PersonnelAdmin.objects.create(
                    user=user,
                    poste=poste,
                    categorie=cats[poste],
                    statut='actif',
                    date_prise_service=date_service,
                    date_naissance=ddn,
                    banque=random.choice([
                        "Coris Bank", "BICIA-B",
                        "Banque Atlantique BF", "UBA Burkina", "SGBB",
                    ]),
                    numero_compte=f"BF{random.randint(10000000, 99999999)}",
                )

                # Contrat
                Contrat.objects.create(
                    personnel_admin=agent,
                    type_contrat=random.choice(['cdi', 'fonctionnaire']),
                    date_debut=date_service,
                    salaire_contractuel=cats[poste].salaire_base,
                    statut='actif',
                )

                crees += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  #{crees:02d} {nom} {prenom}"
                        f"\n      Poste : {self.POSTES_LABELS[poste]}"
                        f" | Naissance : {ddn_str}"
                        f" | Service : {annees_service} ans"
                        f"\n      Login : {username} | Mot de passe : Lycee2024!"
                    )
                )

            except Exception as e:
                erreurs.append(f"{nom} {prenom} : {e}")
                self.stdout.write(
                    self.style.ERROR(f"  ✗ {nom} {prenom} — ERREUR: {e}")
                )

        # Resume
        self.stdout.write("\n" + "="*65)
        self.stdout.write(self.style.SUCCESS(f"  Personnel cree      : {crees}"))
        self.stdout.write(f"  Ignores (existants) : {ignores}")
        self.stdout.write(f"  Erreurs             : {len(erreurs)}")
        self.stdout.write(
            f"  Total personnel admin : {PersonnelAdmin.objects.count()}"
        )
        self.stdout.write("="*65)

        self.stdout.write("\n  RECAPITULATIF PAR POSTE :")
        for poste, label in self.POSTES_LABELS.items():
            nb = PersonnelAdmin.objects.filter(poste=poste).count()
            if nb:
                self.stdout.write(f"    {label:<40} : {nb}")

        self.stdout.write(
            "\n  Mot de passe de tous les comptes : Lycee2024!"
        )
        self.stdout.write(
            "  Voir le personnel : "
            "http://127.0.0.1:8000/personnel/administratif/"
        )
        self.stdout.write(
            "  Admin Django : "
            "http://127.0.0.1:8000/admin/personnel/personneladmin/"
        )

        if erreurs:
            self.stdout.write("\n  ERREURS DETAILLEES :")
            for e in erreurs:
                self.stderr.write(f"    ✗ {e}")
