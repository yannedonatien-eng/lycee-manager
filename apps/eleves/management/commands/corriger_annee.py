"""
apps/eleves/management/commands/corriger_annee.py

Affiche les années scolaires et permet d'en activer une.

UTILISATION :
    python manage.py corriger_annee          # Affiche le diagnostic
    python manage.py corriger_annee --activer 2024-2025   # Active 2024-2025
"""
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Diagnostique et corrige l'année scolaire active"

    def add_arguments(self, parser):
        parser.add_argument(
            '--activer',
            type=str,
            help='Libellé de l\'année à activer (ex: 2024-2025)',
        )

    def handle(self, *args, **options):
        from apps.core.models import AnneeScolaire
        from apps.eleves.models import Inscription, Classe
        from apps.scolarite.models import FraisScolarite

        self.stdout.write("\n" + "="*60)
        self.stdout.write("  DIAGNOSTIC ANNÉES SCOLAIRES")
        self.stdout.write("="*60)

        # Liste toutes les années
        annees = AnneeScolaire.objects.all().order_by('-date_debut')
        for annee in annees:
            nb_inscriptions = Inscription.objects.filter(annee_scolaire=annee).count()
            nb_classes      = Classe.objects.filter(annee_scolaire=annee).count()
            nb_frais        = FraisScolarite.objects.filter(annee_scolaire=annee).count()
            statut = "✓ ACTIVE" if annee.active else "  inactive"

            self.stdout.write(
                f"\n  {statut}  {annee.libelle}"
                f"\n           Classes      : {nb_classes}"
                f"\n           Inscriptions : {nb_inscriptions}"
                f"\n           Frais scol.  : {nb_frais}"
            )

        # Si --activer est passé
        libelle = options.get('activer')
        if libelle:
            try:
                annee_cible = AnneeScolaire.objects.get(libelle=libelle)
                with transaction.atomic():
                    AnneeScolaire.objects.update(active=False)
                    annee_cible.active = True
                    annee_cible.save()
                self.stdout.write(
                    self.style.SUCCESS(f"\n  ✓ Année {libelle} activée !")
                )
            except AnneeScolaire.DoesNotExist:
                self.stderr.write(
                    f"\n  ✗ Année '{libelle}' introuvable."
                    f"\n    Libellés disponibles : "
                    + ", ".join(a.libelle for a in annees)
                )
            return

        # Suggestion automatique
        self.stdout.write("\n" + "-"*60)
        annee_avec_data = None
        for annee in annees:
            if Inscription.objects.filter(annee_scolaire=annee).exists():
                annee_avec_data = annee
                break

        if annee_avec_data:
            active_actuelle = AnneeScolaire.objects.filter(active=True).first()
            if active_actuelle and active_actuelle != annee_avec_data:
                self.stdout.write(
                    self.style.WARNING(
                        f"\n  ⚠ L'année active ({active_actuelle.libelle}) n'a pas de données,"
                        f"\n    mais {annee_avec_data.libelle} contient des inscriptions."
                        f"\n\n  Pour corriger, lancez :"
                        f"\n    python manage.py corriger_annee --activer {annee_avec_data.libelle}"
                    )
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS("\n  ✓ L'année active correspond aux données.")
                )
        self.stdout.write("")
