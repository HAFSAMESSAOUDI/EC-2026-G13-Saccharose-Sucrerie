
"""
utils/helpers.py
============================================================
SUGAR PROCESS GUI

Fonctions utilitaires communes à l'interface.

Fonctionnalités :
- Formatage des nombres et des unités.
- Conversion des unités.
- Préparation des données pour les graphiques.
- Lecture des fichiers pour téléchargement.
- Gestion des statuts de simulation.
============================================================
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd


# ============================================================
# FORMATAGE DES VALEURS
# ============================================================

def format_number(
    value: Any,
    decimals: int = 2,
    separator: bool = True,
) -> str:
    """Formate un nombre avec un nombre défini de décimales."""

    try:
        number = float(value)

        if not math.isfinite(number):
            return "—"

        if separator:
            return f"{number:,.{decimals}f}".replace(",", " ")

        return f"{number:.{decimals}f}"

    except (TypeError, ValueError, OverflowError):
        return "—"


def format_percentage(value: Any, decimals: int = 2) -> str:
    """Convertit une fraction comprise entre 0 et 1 en pourcentage."""
    try:
        return f"{float(value) * 100:.{decimals}f} %"
    except (TypeError, ValueError, OverflowError):
        return "—"


def format_quantity(
    value: Any,
    unit: str,
    decimals: int = 2,
) -> str:
    """Formate une grandeur physique avec son unité."""
    return f"{format_number(value, decimals)} {unit}"


def format_temperature(value: Any) -> str:
    """Formate une température en degrés Celsius."""
    return format_quantity(value, "°C")


def format_pressure(value: Any) -> str:
    """Formate une pression absolue en MPa."""
    return format_quantity(value, "MPa abs")


def format_mass_flow(value: Any) -> str:
    """Formate un débit massique."""
    return format_quantity(value, "kg/h")


def format_power(value: Any) -> str:
    """Formate une puissance thermique."""
    return format_quantity(value, "kW")


def format_energy(value: Any) -> str:
    """Formate une énergie ou un débit énergétique."""
    return format_quantity(value, "kJ/h")


# ============================================================
# CONVERSIONS D'UNITÉS
# ============================================================

def bar_to_mpa(pressure_bar: float) -> float:
    """Convertit une pression en bar vers MPa."""
    return float(pressure_bar) * 0.1


def mpa_to_bar(pressure_mpa: float) -> float:
    """Convertit une pression en MPa vers bar."""
    return float(pressure_mpa) * 10.0


def kw_to_kj_h(power_kw: float) -> float:
    """Convertit une puissance en kW vers kJ/h."""
    return float(power_kw) * 3600.0


def kj_h_to_kw(energy_kj_h: float) -> float:
    """Convertit un débit énergétique en kJ/h vers kW."""
    return float(energy_kj_h) / 3600.0


def fraction_to_percent(fraction: float) -> float:
    """Convertit une fraction massique en pourcentage."""
    return float(fraction) * 100.0


def percent_to_fraction(percent: float) -> float:
    """Convertit un pourcentage en fraction massique."""
    return float(percent) / 100.0


# ============================================================
# GESTION DES STATUTS
# ============================================================

def get_status_label(status: Any) -> str:
    """Retourne un libellé lisible pour un statut."""
    labels = {
        "OK": "Validé",
        "SUCCESS": "Réussi",
        "CONVERGED": "Convergé",
        "FAILED": "Échec",
        "ERROR": "Erreur",
        "WARNING": "Avertissement",
        "REJECTED": "Rejeté",
    }

    key = str(status).upper()
    return labels.get(key, str(status))


def get_status_color(status: Any) -> str:
    """Retourne une couleur associée au statut."""
    colors = {
        "OK": "#2E7D32",
        "SUCCESS": "#2E7D32",
        "CONVERGED": "#2E7D32",
        "FAILED": "#C62828",
        "ERROR": "#C62828",
        "WARNING": "#E09A28",
        "REJECTED": "#C62828",
    }

    return colors.get(str(status).upper(), "#777777")


def is_successful_status(status: Any) -> bool:
    """Indique si un statut correspond à une exécution réussie."""
    return str(status).upper() in {
        "OK",
        "SUCCESS",
        "CONVERGED",
    }


# ============================================================
# CONVERSION DES RÉSULTATS EN STRUCTURES EXPLOITABLES
# ============================================================

def to_plain_dict(data: Any) -> Any:
    """
    Convertit récursivement les objets scientifiques en structures
    Python simples exploitables par Streamlit et Plotly.
    """
    if hasattr(data, "to_dict") and callable(data.to_dict):
        return to_plain_dict(data.to_dict())

    if hasattr(data, "__dataclass_fields__"):
        from dataclasses import asdict
        return to_plain_dict(asdict(data))

    if isinstance(data, dict):
        return {
            str(key): to_plain_dict(value)
            for key, value in data.items()
        }

    if isinstance(data, (list, tuple)):
        return [to_plain_dict(value) for value in data]

    if isinstance(data, Path):
        return str(data)

    if isinstance(data, float) and not math.isfinite(data):
        return None

    if hasattr(data, "item") and callable(data.item):
        try:
            return to_plain_dict(data.item())
        except (ValueError, TypeError):
            pass

    return data


def result_to_dataframe(result: Any) -> pd.DataFrame:
    """Convertit une collection de résultats en DataFrame."""
    data = to_plain_dict(result)

    if isinstance(data, list):
        return pd.DataFrame(data)

    if isinstance(data, dict):
        return pd.DataFrame(data)

    return pd.DataFrame()


def sensitivity_to_dataframe(result: Any) -> pd.DataFrame:
    """Prépare les points d'une analyse de sensibilité."""
    points = getattr(result, "points", [])

    return pd.DataFrame([
        to_plain_dict(point)
        for point in points
    ])


def optimization_to_dataframe(result: Any) -> pd.DataFrame:
    """Prépare les candidats d'une optimisation."""
    candidates = getattr(result, "candidates", [])

    return pd.DataFrame([
        to_plain_dict(candidate)
        for candidate in candidates
    ])


# ============================================================
# GESTION DES FICHIERS
# ============================================================

def read_file_bytes(filepath: str | Path) -> bytes:
    """Lit un fichier et retourne son contenu binaire."""
    path = Path(filepath)

    if not path.is_file():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}"
        )

    return path.read_bytes()


def get_download_filename(filepath: str | Path) -> str:
    """Retourne le nom du fichier à télécharger."""
    return Path(filepath).name


def get_file_extension(filepath: str | Path) -> str:
    """Retourne l'extension d'un fichier sans le point."""
    return Path(filepath).suffix.lower().lstrip(".")


def load_json_file(filepath: str | Path) -> Any:
    """Charge un fichier JSON."""
    path = Path(filepath)

    if not path.is_file():
        raise FileNotFoundError(f"Fichier JSON introuvable : {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def dataframe_to_csv_bytes(dataframe: pd.DataFrame) -> bytes:
    """Convertit un DataFrame en contenu CSV UTF-8."""
    return dataframe.to_csv(index=False).encode("utf-8-sig")


# ============================================================
# INDICATEURS DE PERFORMANCE
# ============================================================

def calculate_success_rate(
    successful: int,
    total: int,
) -> float:
    """Calcule le taux de réussite en pourcentage."""
    if total <= 0:
        return 0.0

    return (successful / total) * 100.0


def calculate_evaporation_ratio(
    evaporated_water_kg_h: float,
    feed_flow_kg_h: float,
) -> float | None:
    """Calcule le rapport entre eau évaporée et alimentation."""
    if feed_flow_kg_h <= 0:
        return None

    return evaporated_water_kg_h / feed_flow_kg_h


def calculate_steam_economy(
    evaporated_water_kg_h: float,
    steam_flow_kg_h: float,
) -> float | None:
    """
    Calcule l'économie de vapeur apparente.

    Attention : nécessite un débit de vapeur motrice réellement
    disponible dans les résultats du modèle.
    """
    if steam_flow_kg_h <= 0:
        return None

    return evaporated_water_kg_h / steam_flow_kg_h


# ============================================================
# VALIDATION DE FICHIERS
# ============================================================

def file_exists(filepath: str | Path) -> bool:
    """Vérifie l'existence d'un fichier."""
    return Path(filepath).is_file()


def directory_exists(directory: str | Path) -> bool:
    """Vérifie l'existence d'un dossier."""
    return Path(directory).is_dir()
