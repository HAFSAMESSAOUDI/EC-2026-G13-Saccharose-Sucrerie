
"""
demo.py
============================================================
SUGAR PROCESS - SCENARIO DE DEMONSTRATION

Exécute un scénario de démonstration reproductible :
1. Chargement des paramètres par défaut.
2. Exécution du scénario de base.
3. Génération du rapport.
4. Génération des graphiques.
5. Affichage des fichiers produits.

L'interface GUI utilise le simulateur scientifique existant.
Aucune équation de procédé n'est recodée ici.
============================================================
"""

from pathlib import Path
import sys

from core.simulator_connector import (
    get_default_inputs,
    run_base_simulation,
    create_base_case_report,
    create_all_plots,
)


def print_section(title: str) -> None:
    """Affiche un titre de section dans le terminal."""
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def run_demo() -> None:
    """Exécute le scénario de démonstration complet."""

    print_section("SUGAR PROCESS - DEMONSTRATION")

    # 1. Chargement des paramètres
    print("\n[1/4] Chargement des paramètres par défaut...")

    inputs = get_default_inputs()

    print("Paramètres chargés avec succès.")
    print(inputs)

    # 2. Exécution de la simulation
    print_section("[2/4] EXECUTION DE LA SIMULATION")

    result = run_base_simulation(inputs)

    if result is None:
        raise RuntimeError(
            "Le simulateur n'a retourné aucun résultat."
        )

    print("Simulation exécutée avec succès.")

    # 3. Génération du rapport
    print_section("[3/4] GENERATION DU RAPPORT")

    report_path = create_base_case_report(result)

    if report_path is not None:
        print(f"Rapport généré : {report_path}")
    else:
        print("Rapport généré. Vérifiez le dossier results/reports.")

    # 4. Génération des graphiques
    print_section("[4/4] GENERATION DES GRAPHIQUES")

    figure_paths = create_all_plots(
        base_case_result=result
    )

    if figure_paths:
        print("\nGraphiques générés :")
        for figure in figure_paths:
            print(f" - {figure}")
    else:
        print(
            "Aucun graphique n'a été retourné. "
            "Vérifiez les données disponibles."
        )

    print_section("DEMONSTRATION TERMINEE")

    print("Le scénario de démonstration a été exécuté.")
    print("Consultez les résultats dans le dossier du simulateur.")


def main() -> None:
    """Point d'entrée du programme."""

    try:
        run_demo()

    except Exception as error:
        print_section("ERREUR DURANT LA DEMONSTRATION")
        print(f"Type d'erreur : {type(error).__name__}")
        print(f"Message       : {error}")

        print(
            "\nVérifiez notamment :\n"
            "- le chemin du simulateur dans config.py ;\n"
            "- les dépendances Python ;\n"
            "- le fonctionnement du connecteur."
        )

        sys.exit(1)


if __name__ == "__main__":
    main()
