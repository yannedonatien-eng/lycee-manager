"""
apps/eleves/management/commands/importer_4eme.py

Commande Django pour importer les eleves de 4eme.

UTILISATION :
    python manage.py importer_4eme
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date
import random


class Command(BaseCommand):
    help = "Importe les 28 eleves de la classe de 4eme"

    ELEVES = [
        ( 1, "BARRO",       "Madina"),
        ( 2, "BARRO",       "Awa"),
        ( 3, "COMPAORE",    "Charole"),
        ( 4, "COMPAORE",    "Jimla Rayinwende R."),
        ( 5, "DARGA",       "Alimata"),
        ( 6, "DIPAMA",      "Wendkouni Elisabeth"),
        ( 7, "GNIGBA",      "Tegwe Carmel Myrtha"),
        ( 8, "GORGO",       "Barkwende Princesse Julie"),
        ( 9, "GUIRE",       "Wendtoin Rainatou"),
        (10, "KABORE",      "Ange Benedicte A."),
        (11, "KARFO",       "Bossira Raissa"),
        (12, "KOANDA",      "Amdiatou"),
        (13, "NANA",        "Catherine Epiphanie"),
        (14, "OUEDRAOGO",   "Hasna Kilho"),
        (15, "OUEDRAOGO",   "Hosnia Kinin"),
        (16, "OUEDRAOGO",   "Wendkouni Amour Gloria"),
        (17, "OUEDRAOGO",   "Wend Kuni Saimatou"),
        (18, "OUEDRAOGO",   "Pricilla Divine Wendinmanegde"),
        (19, "OUELE",       "Ouedouni Kim"),
        (20, "PAFADNAM",    "Oumoul Djamilatou"),
        (21, "SALAUDEM",    "Ikmatou Celia"),
        (22, "SANON",       "Sogoda Latifatou Manuela"),
        (23, "SAM",         "Nebenooma Nicole"),
        (24, "SEOGO",       "Gerianne"),
        (25, "TAPSOBA",     "Neigma Elvire"),
        (26, "YABRE",       "Lea"),
        (27, "ZONGO",       "Rayang-Newende Ornella"),
        (28, "ZOUNGRANA",   "Bakwende Tene Amalia S."),
    ]

    def telephone_bf(self):
        prefixes = ["70", "71", "72", "73", "74", "75", "76", "77", "60", "65"]
        prefix = random.choice(prefixes)
        num = "".join([str(random.randint(0, 9)) for _ in range(6)])
        return f"{prefix} {num[:2]} {num[2:4]} {num[4:]}"

    def date_naissance(self):
        annee = date.today().year - random.randint(14, 18)
        return date(annee, random.randint(1, 12), random.randint(1, 28))

    def handle(self, *args, **options):
        from apps.core.models import AnneeScolaire
        from apps.eleves.models import (
            Eleve, Classe, Inscription, Tuteur,
            LienFamilial, Niveau
        )
        from apps.scolarite.models import TarifScolarite, FraisScolarite

        self.stdout.write("\n" + "="*55)
        self.stdout.write("  IMPORTATION DES ELEVES DE 4EME")
        self.stdout.write("="*55)

        # Annee scolaire active
        annee = AnneeScolaire.get_active()
        if not annee:
            self.stderr.write("ERREUR : Aucune annee scolaire active.")
            return
        self.stdout.write(f"  Annee scolaire : {annee}")

        # Niveau 4eme
        niveau = (
            Niveau.objects.filter(nom__icontains="4").first() or
            Niveau.objects.filter(ordre=3).first()
        )
        if not niveau:
            self.stderr.write("ERREUR : Niveau 4eme introuvable.")
            self.stdout.write("Niveaux disponibles :")
            for n in Niveau.objects.all().order_by('ordre'):
                self.stdout.write(f"  - id={n.pk} nom={n.nom} ordre={n.ordre}")
            return
        self.stdout.write(f"  Niveau : {niveau.nom} (id={niveau.pk})")

        # Classe de 4eme
        classe = Classe.objects.filter(
            niveau=niveau,
            annee_scolaire=annee
        ).first()

        if not classe:
            classe = Classe.objects.create(
                niveau=niveau,
                lettre="A",
                annee_scolaire=annee,
                effectif_max=40,
            )
            self.stdout.write(f"  Classe creee : {classe}")
        else:
            self.stdout.write(f"  Classe : {classe}")

        # Tarif
        tarif = TarifScolarite.objects.filter(
            annee_scolaire=annee,
            niveau=niveau
        ).first()

        if tarif:
            self.stdout.write(f"  Tarif : {int(tarif.montant_total):,} FCFA")
        else:
            self.stdout.write("  Tarif : non defini (frais de scolarite non crees)")

        # Importation
        self.stdout.write("\n" + "-"*55)
        crees = 0
        ignores = 0
        erreurs = []

        for num, nom, prenom in self.ELEVES:
            # Verifie doublon
            if Eleve.objects.filter(nom__iexact=nom, prenom__iexact=prenom).exists():
                existant = Eleve.objects.get(nom__iexact=nom, prenom__iexact=prenom)
                if Inscription.objects.filter(eleve=existant, annee_scolaire=annee).exists():
                    self.stdout.write(f"  #{num:02d} {nom} {prenom} - deja inscrit")
                    ignores += 1
                    continue

            try:
                # Eleve
                eleve = Eleve.objects.create(
                    nom=nom,
                    prenom=prenom,
                    sexe='F',
                    date_naissance=self.date_naissance(),
                    lieu_naissance=random.choice([
                        'Ouagadougou', 'Bobo-Dioulasso',
                        'Koudougou', 'Banfora', 'Ouahigouya',
                    ]),
                    nationalite='Burkinabe',
                    statut='actif',
                    est_redoublant=False,
                )

                # Inscription
                Inscription.objects.create(
                    eleve=eleve,
                    classe=classe,
                    annee_scolaire=annee,
                    date_inscription=date.today(),
                    actif=True,
                    resultat='en_cours',
                )

                # Tuteur
                tuteur = Tuteur.objects.create(
                    nom=nom,
                    prenom=random.choice(['Fatimata', 'Aminata', 'Mariam', 'Adama', 'Boureima']),
                    lien_parente=random.choice(['mere', 'pere']),
                    telephone=self.telephone_bf(),
                    adresse='Ouagadougou, Burkina Faso',
                    profession=random.choice([
                        'Commercant(e)', 'Fonctionnaire',
                        'Enseignant(e)', 'Artisan', 'Agriculteur',
                    ]),
                )
                LienFamilial.objects.create(
                    eleve=eleve,
                    tuteur=tuteur,
                    est_principal=True,
                    peut_recuperer=True,
                )

                # Frais de scolarite
                if tarif:
                    FraisScolarite.objects.get_or_create(
                        eleve=eleve,
                        annee_scolaire=annee,
                        defaults={
                            'tarif': tarif,
                            'montant_du': tarif.montant_total,
                            'statut': 'non_paye',
                        }
                    )

                crees += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  #{num:02d} {nom} {prenom} - cree (mat: {eleve.matricule})"
                    )
                )

            except Exception as e:
                erreurs.append(f"#{num:02d} {nom} {prenom} : {e}")
                self.stdout.write(
                    self.style.ERROR(f"  #{num:02d} {nom} {prenom} - ERREUR: {e}")
                )

        # Resume
        total = Inscription.objects.filter(
            classe=classe, annee_scolaire=annee
        ).count()

        self.stdout.write("\n" + "="*55)
        self.stdout.write(self.style.SUCCESS(f"  Eleves crees    : {crees}"))
        self.stdout.write(f"  Ignores (deja)  : {ignores}")
        self.stdout.write(f"  Erreurs         : {len(erreurs)}")
        self.stdout.write(f"  Total inscrits  : {total}")
        self.stdout.write(f"  Classe id       : {classe.pk}")
        self.stdout.write("="*55)
        self.stdout.write(
            f"\n  Voir la classe : "
            f"http://127.0.0.1:8000/eleves/classes/{classe.pk}/"
        )

        for e in erreurs:
            self.stderr.write(f"  ERREUR: {e}")
