"""
apps/eleves/management/commands/importer_coefficients.py

Importe les coefficients par matière et par niveau
depuis le tableau officiel du lycée.

UTILISATION :
    python manage.py importer_coefficients
"""
from django.core.management.base import BaseCommand
from decimal import Decimal


# ── Données issues du tableau officiel ──────────────────────
#
# Format : {code_matiere: {niveau: coefficient_ou_None}}
# None = matière non enseignée dans ce niveau
#
COEFFICIENTS = {
    'ALL': {  # Allemand
        '6EME': None, '5EME': None, '4EME': 2,    '3EME': 2,
        '2NDE_A': 2,  '2NDE_B': None, '2NDE_C': None,
        '1ERE_A': 2,  '1ERE_B': None, '1ERE_C': None, '1ERE_D': None,
        'TLE_A': 2,   'TLE_B': None,  'TLE_C': None,  'TLE_D': None,
    },
    'ANG': {  # Anglais
        '6EME': 3,   '5EME': 3,    '4EME': 3,    '3EME': 3,
        '2NDE_A': 4, '2NDE_B': None, '2NDE_C': 2,
        '1ERE_A': 4, '1ERE_B': None, '1ERE_C': 2,  '1ERE_D': 2,
        'TLE_A': 4,  'TLE_B': None,  'TLE_C': 2,   'TLE_D': 2,
    },
    'FR': {  # Français
        '6EME': 5,   '5EME': 5,    '4EME': 5,    '3EME': 5,
        '2NDE_A': 5, '2NDE_B': None, '2NDE_C': 3,
        '1ERE_A': 5, '1ERE_B': None, '1ERE_C': 3,  '1ERE_D': 3,
        'TLE_A': 5,  'TLE_B': None,  'TLE_C': 3,   'TLE_D': 3,
    },
    'HG': {  # Histoire-Géographie
        '6EME': 3,   '5EME': 3,    '4EME': 3,    '3EME': 3,
        '2NDE_A': 3, '2NDE_B': None, '2NDE_C': 2,
        '1ERE_A': 3, '1ERE_B': None, '1ERE_C': 2,  '1ERE_D': 2,
        'TLE_A': 3,  'TLE_B': None,  'TLE_C': 2,   'TLE_D': 2,
    },
    'EDC': {  # Education Civique
        '6EME': 2,   '5EME': 2,    '4EME': 2,    '3EME': 2,
        '2NDE_A': 2, '2NDE_B': None, '2NDE_C': 2,
        '1ERE_A': 2, '1ERE_B': None, '1ERE_C': 2,  '1ERE_D': 2,
        'TLE_A': 2,  'TLE_B': None,  'TLE_C': 2,   'TLE_D': 2,
    },
    'MATH': {  # Mathématiques
        '6EME': 5,   '5EME': 5,    '4EME': 5,    '3EME': 5,
        '2NDE_A': 3, '2NDE_B': None, '2NDE_C': 6,
        '1ERE_A': 3, '1ERE_B': None, '1ERE_C': 7,  '1ERE_D': 5,
        'TLE_A': 3,  'TLE_B': None,  'TLE_C': 7,   'TLE_D': 5,
    },
    'SVT': {  # SVT
        '6EME': 3,   '5EME': 3,    '4EME': 3,    '3EME': 3,
        '2NDE_A': 2, '2NDE_B': None, '2NDE_C': 3,
        '1ERE_A': 2, '1ERE_B': None, '1ERE_C': 3,  '1ERE_D': 4,
        'TLE_A': None,'TLE_B': None, 'TLE_C': 3,   'TLE_D': 5,
    },
    'PC': {   # Physique Chimie
        '6EME': None,'5EME': None,  '4EME': 4,    '3EME': 4,
        '2NDE_A': 2, '2NDE_B': None, '2NDE_C': 6,
        '1ERE_A': 2, '1ERE_B': None, '1ERE_C': 7,  '1ERE_D': 5,
        'TLE_A': None,'TLE_B': None, 'TLE_C': 7,   'TLE_D': 5,
    },
    'EPS': {  # EPS
        '6EME': 2,   '5EME': 2,    '4EME': 2,    '3EME': 2,
        '2NDE_A': 2, '2NDE_B': None, '2NDE_C': 2,
        '1ERE_A': 2, '1ERE_B': None, '1ERE_C': 2,  '1ERE_D': 2,
        'TLE_A': 2,  'TLE_B': None,  'TLE_C': 2,   'TLE_D': 2,
    },
    'PHILO': {  # Philosophie
        '6EME': None,'5EME': None,  '4EME': None, '3EME': None,
        '2NDE_A': None,'2NDE_B': None,'2NDE_C': None,
        '1ERE_A': 2, '1ERE_B': None, '1ERE_C': 2,  '1ERE_D': 2,
        'TLE_A': 5,  'TLE_B': None,  'TLE_C': 2,   'TLE_D': 2,
    },
}

# Totaux officiels pour vérification
TOTAUX_ATTENDUS = {
    '6EME': 23, '5EME': 23, '4EME': 29, '3EME': 29,
    '2NDE_A': 25, '2NDE_C': 26,
    '1ERE_A': 27, '1ERE_C': 30, '1ERE_D': 27,
    'TLE_A': 26, 'TLE_C': 30, 'TLE_D': 28,
}


class Command(BaseCommand):
    help = "Importe les coefficients par matière et par niveau"

    def handle(self, *args, **options):
        from apps.emploi_du_temps.models import Matiere
        from apps.notes.models import CoefficientMatiere

        self.stdout.write("\n" + "="*55)
        self.stdout.write("  IMPORT COEFFICIENTS PAR MATIÈRE ET NIVEAU")
        self.stdout.write("="*55)

        crees = 0
        mis_a_jour = 0
        erreurs = []

        for code_matiere, niveaux in COEFFICIENTS.items():
            try:
                matiere = Matiere.objects.get(code=code_matiere)
            except Matiere.DoesNotExist:
                erreurs.append(f"Matière introuvable : {code_matiere}")
                continue

            for niveau, coeff in niveaux.items():
                obj, created = CoefficientMatiere.objects.update_or_create(
                    matiere=matiere,
                    niveau=niveau,
                    defaults={'coefficient': coeff}
                )
                if created:
                    crees += 1
                else:
                    mis_a_jour += 1

        self.stdout.write(f"\n  ✓ {crees} coefficients créés")
        self.stdout.write(f"  ✓ {mis_a_jour} coefficients mis à jour")

        # Vérification des totaux
        self.stdout.write("\n  VÉRIFICATION DES TOTAUX :")
        self.stdout.write(f"  {'Niveau':<12} {'Calculé':>8} {'Attendu':>8} {'OK':>5}")
        self.stdout.write("  " + "-"*38)

        for niveau_code, total_attendu in TOTAUX_ATTENDUS.items():
            coeffs = CoefficientMatiere.objects.filter(
                niveau=niveau_code,
                coefficient__isnull=False
            )
            total_calc = sum(c.coefficient for c in coeffs)
            ok = "✓" if total_calc == total_attendu else "✗"
            self.stdout.write(
                f"  {niveau_code:<12} {total_calc:>8} {total_attendu:>8} {ok:>5}"
            )

        if erreurs:
            self.stdout.write("\n  ERREURS :")
            for e in erreurs:
                self.stderr.write(f"  ✗ {e}")

        self.stdout.write("\n" + "="*55 + "\n")
