
"""
main.py
============================================================
SUGAR PROCESS SIMULATOR

Point d'entrée principal du simulateur de procédé sucrier.

Fonctionnalités :
1. Scénario de référence.
2. Analyse de sensibilité.
3. Optimisation du procédé.
4. Génération automatique des rapports TXT et JSON.
5. Génération automatique des figures PNG.
6. Rapport global après exécution complète.

Lancement :
    python main.py
    python main.py --mode base
    python main.py --mode sensitivity
    python main.py --mode optimization
    python main.py --mode all
============================================================
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from typing import Any, Callable

from scenarios.base_case import (
    run_base_case,
    print_base_case_report,
)

from scenarios.sensitivity import (
    run_sensitivity_analysis,
    print_sensitivity_report,
)

from scenarios.optimization import (
    run_optimization,
    load_optimization_config,
    print_optimization_report,
)

from results.report_generator import (
    generate_base_case_report,
    generate_sensitivity_report,
    generate_optimization_report,
    generate_complete_report,
    print_report_summary,
)

from results.plot_generator import (
    generate_all_plots,
    list_generated_figures,
)


PROJECT_NAME = "SUGAR PROCESS SIMULATOR"
PROJECT_VERSION = "1.3.0"


# ============================================================
# AFFICHAGE
# ============================================================

def print_header() -> None:
    """Affiche l'en-tête général du simulateur."""

    print("\n" + "=" * 76)
    print(f"{PROJECT_NAME:^76}")
    print("SIMULATION ÉNERGÉTIQUE D'UNE SUCRERIE".center(76))
    print("=" * 76)

    print(f"Version : {PROJECT_VERSION}")
    print(f"Date    : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    print("=" * 76)


def print_section(title: str) -> None:
    """Affiche un titre de section."""

    print("\n" + "=" * 76)
    print(title.center(76))
    print("=" * 76)


# ============================================================
# GÉNÉRATION DES RAPPORTS ET FIGURES
# ============================================================

def generate_task_artifacts(
    task_name: str,
    result: Any,
) -> None:
    """
    Génère les fichiers correspondant à une simulation.

    Une erreur de génération de rapport ou de figure ne doit
    pas annuler une simulation scientifique déjà réussie.
    """

    if result is None:
        print("[AVERTISSEMENT] Aucun résultat disponible pour les exports.")
        return

    print_section("GÉNÉRATION DES RÉSULTATS")

    try:
        if task_name == "base":
            report_path = generate_base_case_report(result)
            print(f"[RAPPORT CRÉÉ] {report_path}")

            generated = generate_all_plots(
                base_case_result=result,
            )

        elif task_name == "sensitivity":
            report_path = generate_sensitivity_report(result)
            print(f"[RAPPORT CRÉÉ] {report_path}")

            generated = generate_all_plots(
                sensitivity_result=result,
            )

        elif task_name == "optimization":
            report_path = generate_optimization_report(result)
            print(f"[RAPPORT CRÉÉ] {report_path}")

            generated = generate_all_plots(
                optimization_result=result,
            )

        else:
            print(f"[AVERTISSEMENT] Type de simulation inconnu : {task_name}")
            return

        print(f"Figures créées : {len(generated)}")

    except Exception as exc:
        print(
            "[AVERTISSEMENT] Erreur pendant la génération des fichiers : "
            f"{type(exc).__name__}: {exc}"
        )


# ============================================================
# EXÉCUTION D'UNE SIMULATION
# ============================================================

def execute_task(
    task_name: str,
    task_function: Callable[[], Any],
) -> tuple[bool, Any]:
    """
    Exécute une simulation et génère ses résultats.

    Returns
    -------
    tuple
        (statut de réussite, objet résultat)
    """

    print_section(f"EXÉCUTION : {task_name.upper()}")

    try:
        result = task_function()

        # Affichage du rapport scientifique dans le terminal.
        if task_name == "base":
            print_base_case_report(result)

        elif task_name == "sensitivity":
            print_sensitivity_report(result)

        elif task_name == "optimization":
            print_optimization_report(result)

        # Exportation automatique des résultats.
        generate_task_artifacts(task_name, result)

        print(f"\n[SUCCÈS] {task_name} terminé.")

        return True, result

    except Exception as exc:
        print(f"\n[ERREUR] Échec de {task_name}.")
        print(f"Type d'erreur : {type(exc).__name__}")
        print(f"Description   : {exc}")

        return False, None


# ============================================================
# FONCTIONS DE SIMULATION
# ============================================================

def execute_base_case() -> tuple[bool, Any]:
    """Exécute le scénario de référence."""

    return execute_task(
        "base",
        run_base_case,
    )


def execute_sensitivity() -> tuple[bool, Any]:
    """Exécute l'analyse de sensibilité."""

    return execute_task(
        "sensitivity",
        run_sensitivity_analysis,
    )


def execute_optimization() -> tuple[bool, Any]:
    """Exécute l'optimisation du procédé."""

    def optimization_task():
        config = load_optimization_config(
            objective="minimize_thermal_duty"
        )

        return run_optimization(config=config)

    return execute_task(
        "optimization",
        optimization_task,
    )


# ============================================================
# EXÉCUTION COMPLÈTE
# ============================================================

def execute_all() -> bool:
    """
    Exécute successivement les trois simulations.

    Génère ensuite un rapport global regroupant les résultats.
    """

    print_section("EXÉCUTION COMPLÈTE DU SIMULATEUR")

    tasks = [
        ("base", execute_base_case),
        ("sensitivity", execute_sensitivity),
        ("optimization", execute_optimization),
    ]

    execution_results: dict[str, Any] = {}
    status_results: list[tuple[str, bool]] = []

    for task_name, task_function in tasks:

        success, result = task_function()

        status_results.append((task_name, success))

        if success and result is not None:
            execution_results[task_name] = result

    # --------------------------------------------------------
    # RAPPORT GLOBAL
    # --------------------------------------------------------

    if execution_results:

        print_section("GÉNÉRATION DU RAPPORT GLOBAL")

        try:
            report_path = generate_complete_report(
                execution_results
            )

            print(f"[RAPPORT GLOBAL CRÉÉ] {report_path}")

        except Exception as exc:
            print(
                "[AVERTISSEMENT] Rapport global non généré : "
                f"{type(exc).__name__}: {exc}"
            )

    # --------------------------------------------------------
    # BILAN FINAL
    # --------------------------------------------------------

    print_section("BILAN DE L'EXÉCUTION GLOBALE")

    for task_name, success in status_results:

        status = "RÉUSSI" if success else "ÉCHEC"

        print(f"{task_name.upper():<25} : {status}")

    successful = sum(success for _, success in status_results)
    failed = len(status_results) - successful

    print("-" * 76)

    print(f"Simulations réussies : {successful}/{len(status_results)}")
    print(f"Simulations échouées : {failed}/{len(status_results)}")

    # --------------------------------------------------------
    # LISTE DES FICHIERS
    # --------------------------------------------------------

    print_section("FICHIERS GÉNÉRÉS")

    print_report_summary()

    figures = list_generated_figures()

    print("\nFIGURES DISPONIBLES")
    print("-" * 65)

    if figures:
        for figure in figures:
            print(f"- {figure.name}")
    else:
        print("Aucune figure scientifique disponible.")

    print(f"\nNombre total de figures : {len(figures)}")

    return failed == 0


# ============================================================
# MENU INTERACTIF
# ============================================================

def run_menu() -> bool:
    """Affiche le menu interactif du simulateur."""

    while True:

        print_header()

        print("\nMENU PRINCIPAL")
        print("-" * 76)

        print("1. Exécuter le scénario de référence")
        print("2. Effectuer l'analyse de sensibilité")
        print("3. Lancer l'optimisation du procédé")
        print("4. Exécuter toutes les simulations")
        print("0. Quitter")

        print("-" * 76)

        choice = input("Votre choix : ").strip()

        if choice == "1":
            execute_base_case()

        elif choice == "2":
            execute_sensitivity()

        elif choice == "3":
            execute_optimization()

        elif choice == "4":
            execute_all()

        elif choice == "0":
            print("\nFermeture de SUGAR PROCESS SIMULATOR.")
            return True

        else:
            print("\n[ATTENTION] Choix invalide. Réessayez.")

        input("\nAppuyez sur Entrée pour continuer...")


# ============================================================
# ARGUMENTS DE LIGNE DE COMMANDE
# ============================================================

def parse_arguments() -> argparse.Namespace:
    """Analyse les arguments transmis au programme."""

    parser = argparse.ArgumentParser(
        description=(
            "Simulateur énergétique d'une sucrerie : "
            "évaporation à multiples effets et cristallisation sous vide."
        )
    )

    parser.add_argument(
        "--mode",
        choices=[
            "base",
            "sensitivity",
            "optimization",
            "all",
        ],
        default=None,
        help="Module à exécuter. Sans option, le menu interactif apparaît.",
    )

    return parser.parse_args()


# ============================================================
# FONCTION PRINCIPALE
# ============================================================

def main() -> int:
    """Point d'entrée principal du simulateur."""

    try:
        args = parse_arguments()

        if args.mode is None:
            success = run_menu()

        elif args.mode == "base":
            success, _ = execute_base_case()

        elif args.mode == "sensitivity":
            success, _ = execute_sensitivity()

        elif args.mode == "optimization":
            success, _ = execute_optimization()

        elif args.mode == "all":
            success = execute_all()

        else:
            success = False

        print("\n" + "=" * 76)
        print("FIN DE SUGAR PROCESS SIMULATOR".center(76))
        print("=" * 76)

        return 0 if success else 1

    except KeyboardInterrupt:
        print("\n\n[INTERRUPTION] Simulation interrompue par l'utilisateur.")
        return 130

    except Exception as exc:
        print("\n[ERREUR FATALE]")
        print(f"{type(exc).__name__} : {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
