
"""
results/report_generator.py
============================================================
SUGAR PROCESS SIMULATOR

Générateur automatique de rapports scientifiques.

Fonctionnalités :
- Conversion des objets de résultats en données lisibles.
- Génération du rapport du scénario de référence.
- Génération du rapport de sensibilité.
- Génération du rapport d'optimisation.
- Génération d'un rapport global.
- Exportation au format TXT et JSON.

Les rapports sont enregistrés dans results/reports/.
============================================================
"""

from __future__ import annotations

import json
import math
from dataclasses import fields, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


PROJECT_NAME = "SUGAR PROCESS SIMULATOR"
PROJECT_VERSION = "1.3.0"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIRECTORY = PROJECT_ROOT / "results" / "reports"


# ============================================================
# CONVERSION DES OBJETS
# ============================================================

def to_serializable(value: Any) -> Any:
    """Convertit récursivement un objet en structure sérialisable."""

    if value is None:
        return None

    if isinstance(value, Enum):
        return value.value

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, (str, int, bool)):
        return value

    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)

    if isinstance(value, dict):
        return {
            str(key): to_serializable(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [to_serializable(item) for item in value]

    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_serializable(getattr(value, field.name))
            for field in fields(value)
        }

    if hasattr(value, "to_dict") and callable(value.to_dict):
        try:
            return to_serializable(value.to_dict())
        except Exception:
            pass

    if hasattr(value, "__dict__"):
        return {
            key: to_serializable(item)
            for key, item in vars(value).items()
            if not key.startswith("_")
        }

    # Gestion des nombres provenant de bibliothèques numériques.
    if hasattr(value, "item") and callable(value.item):
        try:
            return to_serializable(value.item())
        except Exception:
            pass

    return str(value)


# ============================================================
# FORMATAGE
# ============================================================

def _format_value(value: Any, level: int = 0) -> list[str]:
    """Transforme une structure en lignes de texte hiérarchisées."""

    indent = "    " * level
    lines: list[str] = []

    if isinstance(value, dict):
        for key, item in value.items():
            label = str(key).replace("_", " ").capitalize()

            if isinstance(item, (dict, list)):
                lines.append(f"{indent}{label} :")
                lines.extend(_format_value(item, level + 1))
            else:
                lines.append(f"{indent}{label} : {item}")

    elif isinstance(value, list):
        if not value:
            lines.append(f"{indent}(Aucune donnée)")
        else:
            for index, item in enumerate(value, start=1):
                lines.append(f"{indent}Élément {index} :")
                lines.extend(_format_value(item, level + 1))

    else:
        lines.append(f"{indent}{value}")

    return lines


def _report_header(title: str) -> list[str]:
    """Construit l'en-tête d'un rapport."""

    now = datetime.now().astimezone()

    return [
        "=" * 88,
        PROJECT_NAME.center(88),
        "RAPPORT SCIENTIFIQUE DE SIMULATION".center(88),
        "=" * 88,
        "",
        f"Titre       : {title}",
        f"Version     : {PROJECT_VERSION}",
        f"Date        : {now.strftime('%d/%m/%Y %H:%M:%S %Z')}",
        "",
        "-" * 88,
        "",
    ]


# ============================================================
# EXPORTATION
# ============================================================

def save_report(
    title: str,
    data: Any,
    filename: str,
    export_json: bool = True,
) -> Path:
    """
    Enregistre un rapport TXT et, facultativement, un fichier JSON.

    Parameters
    ----------
    title:
        Titre du rapport.
    data:
        Objet ou dictionnaire contenant les résultats.
    filename:
        Nom du fichier TXT.
    export_json:
        Active également l'exportation JSON.

    Returns
    -------
    Path
        Chemin du rapport TXT.
    """

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Le nom du rapport doit être une chaîne non vide.")

    if Path(filename).name != filename:
        raise ValueError("Le nom du fichier ne doit pas contenir de chemin.")

    if not filename.lower().endswith(".txt"):
        filename += ".txt"

    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    serializable_data = to_serializable(data)

    lines = _report_header(title)
    lines.extend(_format_value(serializable_data))

    lines.extend([
        "",
        "-" * 88,
        "FIN DU RAPPORT".center(88),
        "=" * 88,
    ])

    report_path = REPORT_DIRECTORY / filename
    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    if export_json:
        json_path = report_path.with_suffix(".json")
        json_path.write_text(
            json.dumps(
                serializable_data,
                indent=4,
                ensure_ascii=False,
                allow_nan=False,
            ),
            encoding="utf-8",
        )

    return report_path


# ============================================================
# RAPPORTS SPÉCIALISÉS
# ============================================================

def generate_base_case_report(result: Any) -> Path:
    """Génère le rapport du scénario de référence."""

    if result is None:
        raise ValueError("Le résultat du scénario de référence est absent.")

    return save_report(
        title="Scénario de référence",
        data=result,
        filename="base_case_report.txt",
    )


def generate_sensitivity_report(result: Any) -> Path:
    """Génère le rapport de l'analyse de sensibilité."""

    if result is None:
        raise ValueError("Le résultat de sensibilité est absent.")

    return save_report(
        title="Analyse de sensibilité",
        data=result,
        filename="sensitivity_report.txt",
    )


def generate_optimization_report(result: Any) -> Path:
    """Génère le rapport d'optimisation."""

    if result is None:
        raise ValueError("Le résultat d'optimisation est absent.")

    return save_report(
        title="Optimisation du procédé",
        data=result,
        filename="optimization_report.txt",
    )


def generate_complete_report(results: dict[str, Any]) -> Path:
    """
    Génère un rapport global regroupant les simulations disponibles.

    Exemple :
        {
            "base_case": base_result,
            "sensitivity": sensitivity_result,
            "optimization": optimization_result
        }
    """

    if not isinstance(results, dict) or not results:
        raise ValueError("Les résultats globaux doivent être un dictionnaire non vide.")

    return save_report(
        title="Rapport complet du simulateur",
        data=results,
        filename="complete_simulation_report.txt",
    )


# ============================================================
# UTILITAIRES
# ============================================================

def list_generated_reports() -> list[Path]:
    """Retourne la liste des rapports TXT présents."""

    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    return sorted(REPORT_DIRECTORY.glob("*.txt"))


def print_report_summary() -> None:
    """Affiche les rapports générés."""

    reports = list_generated_reports()

    print("\n" + "=" * 65)
    print("RAPPORTS GÉNÉRÉS")
    print("=" * 65)

    if not reports:
        print("Aucun rapport disponible.")
        return

    for report in reports:
        print(f"- {report.name}")

    print(f"\nNombre de rapports : {len(reports)}")
    print(f"Dossier : {REPORT_DIRECTORY}")


# ============================================================
# TEST AUTONOME
# ============================================================

def main() -> None:
    """Teste le fonctionnement du générateur."""

    demonstration_data = {
        "project": PROJECT_NAME,
        "test": "Générateur de rapports opérationnel",
        "mass_balance": {
            "feed_kg_h": 10000.0,
            "product_kg_h": 8750.0,
            "evaporated_water_kg_h": 1250.0,
        },
        "validation": {
            "status": "TEST",
        },
    }

    path = save_report(
        title="Test du générateur de rapports",
        data=demonstration_data,
        filename="generator_test_report.txt",
    )

    print(f"Rapport de test créé : {path}")
    print_report_summary()


if __name__ == "__main__":
    main()
