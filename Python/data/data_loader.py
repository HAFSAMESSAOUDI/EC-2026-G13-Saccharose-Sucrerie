
"""
data/data_loader.py
============================================================

Gestionnaire centralisé des données JSON de
SUGAR PROCESS SIMULATOR.

Fichiers gérés :
    - input_data.json
    - reference_data.json
    - scenarios.json

Fonctionnalités :
    1. Chargement sécurisé des fichiers JSON.
    2. Vérification de leur présence.
    3. Validation de leur structure générale.
    4. Vérification des paramètres numériques.
    5. Accès centralisé aux données du projet.
    6. Messages d'erreur explicites.

Convention :
    - Les chemins sont calculés relativement à ce fichier.
    - Les données JSON sont retournées sous forme de dictionnaires.
    - Les fichiers sources ne sont jamais modifiés.

Version : 1.0.0
============================================================
"""

from __future__ import annotations

import json
import math

from pathlib import Path
from typing import Any


# ============================================================
# CONFIGURATION
# ============================================================

DATA_DIRECTORY = Path(__file__).resolve().parent

INPUT_DATA_FILE = DATA_DIRECTORY / "input_data.json"
REFERENCE_DATA_FILE = DATA_DIRECTORY / "reference_data.json"
SCENARIOS_FILE = DATA_DIRECTORY / "scenarios.json"


# ============================================================
# EXCEPTIONS
# ============================================================

class DataLoaderError(Exception):
    """Erreur générale du gestionnaire de données."""


class DataFileNotFoundError(DataLoaderError):
    """Fichier de données absent."""


class DataFileFormatError(DataLoaderError):
    """Fichier JSON invalide."""


class DataValidationError(DataLoaderError):
    """Données incohérentes ou invalides."""


# ============================================================
# CHARGEMENT JSON
# ============================================================

def load_json_file(file_path: Path) -> dict[str, Any]:
    """
    Charge un fichier JSON.

    Parameters
    ----------
    file_path : Path
        Chemin du fichier JSON.

    Returns
    -------
    dict
        Données chargées.
    """

    if not isinstance(file_path, Path):
        raise DataValidationError(
            "Le chemin du fichier doit être un objet Path."
        )

    if not file_path.exists():
        raise DataFileNotFoundError(
            f"Fichier introuvable : {file_path}"
        )

    if not file_path.is_file():
        raise DataFileNotFoundError(
            f"Le chemin indiqué n'est pas un fichier : {file_path}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as exc:
        raise DataFileFormatError(
            f"Erreur JSON dans {file_path.name} : "
            f"ligne {exc.lineno}, colonne {exc.colno}."
        ) from exc

    except OSError as exc:
        raise DataLoaderError(
            f"Impossible de lire {file_path} : {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise DataFileFormatError(
            f"{file_path.name} doit contenir un objet JSON."
        )

    return data


# ============================================================
# VALIDATION DES VALEURS
# ============================================================

def _require_key(
    data: dict[str, Any],
    key: str,
    context: str
) -> Any:
    """Vérifie la présence d'une clé obligatoire."""

    if key not in data:
        raise DataValidationError(
            f"Clé obligatoire absente : {context}.{key}"
        )

    return data[key]


def _require_number(
    value: Any,
    name: str,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    """Vérifie qu'une valeur est un nombre fini dans les limites."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DataValidationError(
            f"{name} doit être un nombre."
        )

    number = float(value)

    if not math.isfinite(number):
        raise DataValidationError(
            f"{name} doit être une valeur finie."
        )

    if minimum is not None and number < minimum:
        raise DataValidationError(
            f"{name} doit être supérieur ou égal à {minimum}."
        )

    if maximum is not None and number > maximum:
        raise DataValidationError(
            f"{name} doit être inférieur ou égal à {maximum}."
        )

    return number


def _require_number_list(
    values: Any,
    name: str,
    minimum: float | None = None,
    maximum: float | None = None,
) -> None:
    """Vérifie une liste non vide de valeurs numériques."""

    if not isinstance(values, list) or not values:
        raise DataValidationError(
            f"{name} doit être une liste non vide."
        )

    for index, value in enumerate(values):
        _require_number(
            value,
            f"{name}[{index}]",
            minimum,
            maximum
        )


# ============================================================
# VALIDATION DU CAS DE BASE
# ============================================================

def validate_input_data(data: dict[str, Any]) -> None:
    """Valide les données du cas industriel de référence."""

    feed = _require_key(data, "feed", "input_data")
    evaporator = _require_key(data, "evaporator", "input_data")
    crystallizer = _require_key(data, "crystallizer", "input_data")

    if not all(
        isinstance(section, dict)
        for section in (feed, evaporator, crystallizer)
    ):
        raise DataValidationError(
            "Les sections feed, evaporator et crystallizer "
            "doivent être des objets JSON."
        )

    _require_number(
        _require_key(feed, "flow_kg_h", "feed"),
        "feed.flow_kg_h",
        minimum=0.0
    )

    _require_number(
        _require_key(feed, "temperature_C", "feed"),
        "feed.temperature_C",
        minimum=-273.15
    )

    fractions = _require_key(
        feed, "mass_fractions", "feed"
    )

    if not isinstance(fractions, dict):
        raise DataValidationError(
            "feed.mass_fractions doit être un objet JSON."
        )

    required_fractions = (
        "water",
        "sucrose",
        "reducing_sugars",
        "soluble_non_sugars",
        "insoluble_solids",
    )

    total_fraction = 0.0

    for name in required_fractions:
        value = _require_number(
            _require_key(fractions, name, "mass_fractions"),
            f"mass_fractions.{name}",
            minimum=0.0,
            maximum=1.0
        )
        total_fraction += value

    if not math.isclose(
        total_fraction,
        1.0,
        rel_tol=0.0,
        abs_tol=1e-9
    ):
        raise DataValidationError(
            "La somme des fractions massiques de l'alimentation "
            f"doit être égale à 1. Valeur obtenue : {total_fraction}."
        )

    effects = _require_number(
        _require_key(
            evaporator, "number_of_effects", "evaporator"
        ),
        "evaporator.number_of_effects",
        minimum=1
    )

    if not effects.is_integer():
        raise DataValidationError(
            "evaporator.number_of_effects doit être un entier."
        )

    _require_number(
        _require_key(
            evaporator,
            "target_soluble_solids_fraction",
            "evaporator"
        ),
        "evaporator.target_soluble_solids_fraction",
        minimum=0.0,
        maximum=1.0
    )

    for name in (
        "steam_pressure_MPa_abs",
        "last_effect_pressure_MPa_abs",
    ):
        _require_number(
            _require_key(evaporator, name, "evaporator"),
            f"evaporator.{name}",
            minimum=0.0
        )

    _require_number(
        _require_key(
            crystallizer, "temperature_C", "crystallizer"
        ),
        "crystallizer.temperature_C",
        minimum=-273.15
    )

    _require_number(
        _require_key(
            crystallizer, "pressure_MPa_abs", "crystallizer"
        ),
        "crystallizer.pressure_MPa_abs",
        minimum=0.0
    )

    for name in (
        "seed_crystals_kg_h",
        "evaporated_water_kg_h",
    ):
        _require_number(
            _require_key(crystallizer, name, "crystallizer"),
            f"crystallizer.{name}",
            minimum=0.0
        )


# ============================================================
# VALIDATION DES DONNÉES DE RÉFÉRENCE
# ============================================================

def validate_reference_data(data: dict[str, Any]) -> None:
    """Valide les données thermodynamiques et de solubilité."""

    thermodynamics = _require_key(
        data, "thermodynamics", "reference_data"
    )

    solubility = _require_key(
        data, "sucrose_solubility", "reference_data"
    )

    if not isinstance(thermodynamics, dict):
        raise DataValidationError(
            "thermodynamics doit être un objet JSON."
        )

    if not isinstance(solubility, dict):
        raise DataValidationError(
            "sucrose_solubility doit être un objet JSON."
        )

    saturation_data = _require_key(
        thermodynamics,
        "saturation_temperature",
        "thermodynamics"
    )

    if not isinstance(saturation_data, list) or not saturation_data:
        raise DataValidationError(
            "thermodynamics.saturation_temperature "
            "doit être une liste non vide."
        )

    for index, point in enumerate(saturation_data):
        if not isinstance(point, dict):
            raise DataValidationError(
                f"Point thermodynamique {index} invalide."
            )

        _require_number(
            _require_key(
                point, "pressure_MPa_abs", f"saturation_temperature[{index}]"
            ),
            f"saturation_temperature[{index}].pressure_MPa_abs",
            minimum=0.0
        )

        _require_number(
            _require_key(
                point, "temperature_C", f"saturation_temperature[{index}]"
            ),
            f"saturation_temperature[{index}].temperature_C",
            minimum=-273.15
        )

    solubility_data = _require_key(
        solubility, "data", "sucrose_solubility"
    )

    if not isinstance(solubility_data, list) or not solubility_data:
        raise DataValidationError(
            "sucrose_solubility.data doit être une liste non vide."
        )

    previous_temperature = None

    for index, point in enumerate(solubility_data):
        if not isinstance(point, dict):
            raise DataValidationError(
                f"Point de solubilité {index} invalide."
            )

        temperature = _require_number(
            _require_key(
                point, "temperature_C", f"solubility[{index}]"
            ),
            f"solubility[{index}].temperature_C",
            minimum=-273.15
        )

        _require_number(
            _require_key(
                point,
                "solubility_kg_kg_water",
                f"solubility[{index}]"
            ),
            f"solubility[{index}].solubility_kg_kg_water",
            minimum=0.0
        )

        if (
            previous_temperature is not None
            and temperature <= previous_temperature
        ):
            raise DataValidationError(
                "Les températures de la table de solubilité "
                "doivent être strictement croissantes."
            )

        previous_temperature = temperature


# ============================================================
# VALIDATION DES SCÉNARIOS
# ============================================================

def validate_scenarios(data: dict[str, Any]) -> None:
    """Valide les plages des scénarios de sensibilité et optimisation."""

    sensitivity = _require_key(
        data, "sensitivity", "scenarios"
    )

    optimization = _require_key(
        data, "optimization", "scenarios"
    )

    if not isinstance(sensitivity, dict) or not isinstance(optimization, dict):
        raise DataValidationError(
            "Les sections sensitivity et optimization "
            "doivent être des objets JSON."
        )

    specifications = {
        "number_of_effects": (1, None),
        "target_soluble_solids_fraction": (0, 1),
        "crystallization_temperature_C": (-273.15, None),
        "crystallizer_evaporated_water_kg_h": (0, None),
        "seed_crystals_kg_h": (0, None),
    }

    for section_name, section in (
        ("sensitivity", sensitivity),
        ("optimization", optimization),
    ):
        for name, (minimum, maximum) in specifications.items():
            values = _require_key(section, name, section_name)

            _require_number_list(
                values,
                f"{section_name}.{name}",
                minimum,
                maximum
            )

        effects = section["number_of_effects"]

        if any(not float(value).is_integer() for value in effects):
            raise DataValidationError(
                f"{section_name}.number_of_effects "
                "doit contenir uniquement des entiers."
            )

    objectives = _require_key(
        optimization, "objectives", "optimization"
    )

    if not isinstance(objectives, list) or not objectives:
        raise DataValidationError(
            "optimization.objectives doit être une liste non vide."
        )

    allowed_objectives = {
        "maximize_sucrose_recovery",
        "minimize_thermal_duty",
    }

    if not all(
        isinstance(objective, str)
        and objective in allowed_objectives
        for objective in objectives
    ):
        raise DataValidationError(
            "Une ou plusieurs fonctions objectif sont inconnues."
        )


# ============================================================
# CHARGEMENT CENTRALISÉ
# ============================================================

def load_input_data(
    validate: bool = True
) -> dict[str, Any]:
    """Charge les données du cas de base."""

    data = load_json_file(INPUT_DATA_FILE)

    if validate:
        validate_input_data(data)

    return data


def load_reference_data(
    validate: bool = True
) -> dict[str, Any]:
    """Charge les données de référence."""

    data = load_json_file(REFERENCE_DATA_FILE)

    if validate:
        validate_reference_data(data)

    return data


def load_scenarios(
    validate: bool = True
) -> dict[str, Any]:
    """Charge les scénarios de sensibilité et d'optimisation."""

    data = load_json_file(SCENARIOS_FILE)

    if validate:
        validate_scenarios(data)

    return data


def load_all_data() -> dict[str, dict[str, Any]]:
    """
    Charge et valide l'ensemble des fichiers JSON.

    Returns
    -------
    dict
        Dictionnaire contenant input_data, reference_data et scenarios.
    """

    return {
        "input_data": load_input_data(),
        "reference_data": load_reference_data(),
        "scenarios": load_scenarios(),
    }


# ============================================================
# VÉRIFICATION GLOBALE
# ============================================================

def check_data_files() -> dict[str, Any]:
    """Vérifie l'existence et la validité des trois fichiers."""

    report = {
        "success": False,
        "files": {},
        "errors": [],
    }

    loaders = {
        "input_data.json": load_input_data,
        "reference_data.json": load_reference_data,
        "scenarios.json": load_scenarios,
    }

    for filename, loader in loaders.items():
        try:
            loader()
            report["files"][filename] = "VALID"

        except DataLoaderError as exc:
            report["files"][filename] = "INVALID"
            report["errors"].append(str(exc))

    report["success"] = not report["errors"]

    return report


# ============================================================
# RAPPORT
# ============================================================

def print_data_report() -> None:
    """Affiche le rapport de vérification des données."""

    report = check_data_files()

    print("\n" + "=" * 65)
    print("SUGAR PROCESS SIMULATOR - DATA VALIDATION")
    print("=" * 65)

    for filename, status in report["files"].items():
        print(f"{filename:<30} : {status}")

    print("-" * 65)

    if report["success"]:
        print("STATUT GLOBAL : VALIDATION RÉUSSIE")
    else:
        print("STATUT GLOBAL : ERREURS DÉTECTÉES")

        for error in report["errors"]:
            print(f" - {error}")

    print("=" * 65)


# ============================================================
# TEST AUTONOME
# ============================================================

def main() -> None:
    """Point d'entrée pour tester le gestionnaire."""

    print_data_report()


if __name__ == "__main__":
    main()
