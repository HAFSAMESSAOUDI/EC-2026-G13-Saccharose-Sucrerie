
"""
results/plot_generator.py
============================================================
SUGAR PROCESS SIMULATOR

Générateur de graphiques scientifiques avec Matplotlib.

Graphiques prévus :
1. Profil d'évaporation par effet.
2. Analyse de sensibilité.
3. Résultats d'optimisation.
4. Performances énergétiques.

Les figures sont enregistrées dans results/figures/.

Les graphiques ne sont produits que si les données nécessaires
sont présentes dans les résultats transmis.
============================================================
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import math

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIGURE_DIRECTORY = PROJECT_ROOT / "results" / "figures"

FIGURE_DPI = 300


# ============================================================
# CONVERSION ET RECHERCHE DES DONNÉES
# ============================================================

def _to_dict(value: Any) -> Any:
    """Convertit un objet en dictionnaire ou liste exploitable."""

    from results.report_generator import to_serializable

    return to_serializable(value)


def _normalise_key(key: str) -> str:
    """Normalise un nom de variable."""

    return (
        str(key)
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def _find_values(
    data: Any,
    possible_names: tuple[str, ...],
) -> list[Any]:
    """Recherche récursivement une variable dans les résultats."""

    target_names = {_normalise_key(name) for name in possible_names}
    found = []

    if isinstance(data, dict):
        for key, value in data.items():
            if _normalise_key(key) in target_names:
                found.append(value)

            found.extend(_find_values(value, possible_names))

    elif isinstance(data, list):
        for item in data:
            found.extend(_find_values(item, possible_names))

    return found


def _first_value(data: Any, names: tuple[str, ...]) -> Any:
    """Retourne la première valeur trouvée."""

    values = _find_values(data, names)

    for value in values:
        if value is not None:
            return value

    return None


def _as_records(value: Any) -> list[dict]:
    """Extrait une liste d'enregistrements."""

    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]

    return []


def _numeric(value: Any) -> bool:
    """Vérifie qu'une valeur est numérique et finie."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _save_figure(fig: plt.Figure, filename: str) -> Path:
    """Enregistre une figure au format PNG."""

    FIGURE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    if Path(filename).name != filename:
        raise ValueError("Le nom de la figure ne doit pas contenir de chemin.")

    if not filename.lower().endswith(".png"):
        filename += ".png"

    path = FIGURE_DIRECTORY / filename

    fig.savefig(
        path,
        dpi=FIGURE_DPI,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    return path


# ============================================================
# PROFIL D'ÉVAPORATION
# ============================================================

def plot_evaporation_profile(result: Any) -> Path | None:
    """
    Trace la quantité d'eau évaporée dans chaque effet.

    Les données doivent contenir une liste 'effects' dont les
    éléments possèdent une variable reconnue d'évaporation.
    """

    data = _to_dict(result)

    effects = _first_value(data, ("effects", "effect_results"))
    records = _as_records(effects)

    if not records:
        print("[INFO] Profil d'évaporation ignoré : effets détaillés absents.")
        return None

    evaporation_names = (
        "evaporated_water_kg_h",
        "evaporation_kg_h",
        "water_evaporated_kg_h",
        "vapor_flow_kg_h",
        "evaporated_water",
    )

    values = []

    for record in records:
        value = None

        for name in evaporation_names:
            candidate = record.get(name)
            if _numeric(candidate):
                value = float(candidate)
                break

        if value is None:
            print("[INFO] Profil d'évaporation ignoré : données incomplètes.")
            return None

        values.append(value)

    fig, ax = plt.subplots(figsize=(9, 5))

    positions = list(range(1, len(values) + 1))

    ax.bar(positions, values)

    ax.set_title("Profil d'évaporation par effet")
    ax.set_xlabel("Numéro de l'effet")
    ax.set_ylabel("Eau évaporée (kg/h)")
    ax.set_xticks(positions)

    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    return _save_figure(fig, "evaporation_profile.png")


# ============================================================
# ANALYSE DE SENSIBILITÉ
# ============================================================

def plot_sensitivity_analysis(result: Any) -> Path | None:
    """
    Trace les résultats de sensibilité.

    Le module recherche une liste de points et identifie
    automatiquement les variables numériques disponibles.
    """

    data = _to_dict(result)

    points = _first_value(
        data,
        ("points", "sensitivity_points", "results"),
    )

    records = _as_records(points)

    if not records:
        print("[INFO] Graphique de sensibilité ignoré : points absents.")
        return None

    x_names = (
        "parameter_value",
        "value",
        "parameter",
        "input_value",
    )

    y_names = (
        "crystal_mass_kg_h",
        "crystals_kg_h",
        "crystal_mass_out_kg_h",
        "total_evaporated_water_kg_h",
        "thermal_duty_kW",
        "sucrose_recovery",
        "recovery_percent",
    )

    def get_numeric(record: dict, names: tuple[str, ...]):
        for name in names:
            value = record.get(name)
            if _numeric(value):
                return float(value)
        return None

    x_values = []
    y_values = []

    for record in records:
        x = get_numeric(record, x_names)
        y = get_numeric(record, y_names)

        if x is not None and y is not None:
            x_values.append(x)
            y_values.append(y)

    if len(x_values) < 2:
        print(
            "[INFO] Graphique de sensibilité ignoré : "
            "deux points numériques compatibles sont nécessaires."
        )
        return None

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.plot(
        x_values,
        y_values,
        marker="o",
        linewidth=1.8,
    )

    ax.set_title("Analyse de sensibilité")
    ax.set_xlabel("Valeur du paramètre étudié")
    ax.set_ylabel("Réponse du procédé")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    return _save_figure(fig, "sensitivity_analysis.png")


# ============================================================
# OPTIMISATION
# ============================================================

def plot_optimization_results(result: Any) -> Path | None:
    """
    Trace les meilleures solutions d'optimisation.

    Le graphique utilise les candidats disponibles et une
    variable numérique commune, si elle est identifiable.
    """

    data = _to_dict(result)

    candidates = _first_value(
        data,
        ("candidates", "solutions", "feasible_candidates"),
    )

    records = _as_records(candidates)

    if not records:
        print("[INFO] Graphique d'optimisation ignoré : candidats absents.")
        return None

    objective_names = (
        "thermal_duty_kW",
        "total_thermal_duty_kW",
        "sucrose_recovery",
        "recovery",
        "recovery_percent",
        "crystal_mass_kg_h",
    )

    selected_name = None

    for name in objective_names:
        if any(_numeric(record.get(name)) for record in records):
            selected_name = name
            break

    if selected_name is None:
        print("[INFO] Graphique d'optimisation ignoré : objectif numérique absent.")
        return None

    values = [
        float(record[selected_name])
        for record in records
        if _numeric(record.get(selected_name))
    ]

    if len(values) < 2:
        print("[INFO] Graphique d'optimisation ignoré : candidats insuffisants.")
        return None

    values.sort()

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.plot(
        range(1, len(values) + 1),
        values,
        marker=".",
        linewidth=1.2,
    )

    ax.set_title("Classement des solutions d'optimisation")
    ax.set_xlabel("Rang des solutions")
    ax.set_ylabel(selected_name.replace("_", " "))
    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    return _save_figure(fig, "optimization_results.png")


# ============================================================
# PERFORMANCES ÉNERGÉTIQUES
# ============================================================

def plot_energy_performance(result: Any) -> Path | None:
    """
    Trace les indicateurs énergétiques disponibles.

    Les indicateurs absents ne sont pas remplacés par des
    valeurs estimées.
    """

    data = _to_dict(result)

    duty_names = (
        "total_thermal_duty_kW",
        "thermal_duty_kW",
        "heat_duty_kW",
    )

    steam_names = (
        "equivalent_single_effect_steam_kg_h",
        "steam_consumption_kg_h",
        "live_steam_kg_h",
    )

    duty = _first_value(data, duty_names)
    steam = _first_value(data, steam_names)

    available = []

    if _numeric(duty):
        available.append(("Charge thermique", float(duty), "kW"))

    if _numeric(steam):
        available.append(("Vapeur équivalente", float(steam), "kg/h"))

    if not available:
        print("[INFO] Graphique énergétique ignoré : indicateurs absents.")
        return None

    fig, ax = plt.subplots(figsize=(8, 5))

    labels = [item[0] for item in available]
    values = [item[1] for item in available]

    bars = ax.bar(labels, values)

    ax.set_title("Indicateurs énergétiques du procédé")
    ax.set_ylabel("Valeur numérique")
    ax.grid(axis="y", alpha=0.3)

    for bar, value, unit in zip(bars, values, [x[2] for x in available]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.2f} {unit}",
            ha="center",
            va="bottom",
        )

    fig.tight_layout()

    return _save_figure(fig, "energy_performance.png")


# ============================================================
# GÉNÉRATION GROUPÉE
# ============================================================

def generate_all_plots(
    base_case_result: Any = None,
    sensitivity_result: Any = None,
    optimization_result: Any = None,
) -> list[Path]:
    """
    Génère tous les graphiques compatibles avec les résultats fournis.

    Les résultats peuvent être transmis indépendamment.
    """

    FIGURE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    generated: list[Path] = []

    tasks = [
        (
            "Profil d'évaporation",
            plot_evaporation_profile,
            base_case_result,
        ),
        (
            "Performances énergétiques",
            plot_energy_performance,
            base_case_result,
        ),
        (
            "Analyse de sensibilité",
            plot_sensitivity_analysis,
            sensitivity_result,
        ),
        (
            "Optimisation",
            plot_optimization_results,
            optimization_result,
        ),
    ]

    for title, function, result in tasks:
        if result is None:
            continue

        try:
            path = function(result)

            if path is not None:
                generated.append(path)
                print(f"[FIGURE CRÉÉE] {title} : {path.name}")

        except Exception as exc:
            print(
                f"[AVERTISSEMENT] Figure '{title}' non générée : "
                f"{type(exc).__name__}: {exc}"
            )

    print("\n" + "=" * 65)
    print("BILAN DE GÉNÉRATION DES FIGURES")
    print("=" * 65)
    print(f"Figures créées : {len(generated)}")
    print(f"Dossier        : {FIGURE_DIRECTORY}")

    return generated


# ============================================================
# UTILITAIRES
# ============================================================

def list_generated_figures() -> list[Path]:
    """Retourne les fichiers PNG générés."""

    FIGURE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    return sorted(FIGURE_DIRECTORY.glob("*.png"))


def main() -> None:
    """Vérifie le fonctionnement du générateur."""

    FIGURE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    print("Générateur de figures initialisé.")
    print(f"Dossier de sortie : {FIGURE_DIRECTORY}")
    print(f"Figures existantes : {len(list_generated_figures())}")
    print(
        "Aucune figure scientifique n'est créée sans résultats "
        "de simulation compatibles."
    )


if __name__ == "__main__":
    main()
