
"""
core/simulator_connector.py
============================================================
BRIXIA

Connecteur entre l'interface Streamlit et le moteur scientifique
SUGAR_PROCESS_SIMULATOR.

Responsabilités :
- Localiser le simulateur scientifique.
- Charger ses modules sans dupliquer les calculs.
- Gérer les configurations distinctes de la GUI et du simulateur.
- Exécuter le cas de base.
- Exécuter les analyses de sensibilité.
- Exécuter les optimisations.
- Générer les rapports et les graphiques.
- Récupérer les fichiers produits.

Le connecteur ne contient aucune équation scientifique.
============================================================
"""

from __future__ import annotations

import importlib
import importlib.util
import sys

from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from typing import Any, Iterator


# ============================================================
# 1. CONFIGURATION DE LA GUI
# ============================================================

GUI_ROOT = Path(__file__).resolve().parents[1]
GUI_CONFIG_PATH = GUI_ROOT / "config.py"

if not GUI_CONFIG_PATH.is_file():
    raise ImportError(
        "Impossible de trouver config.py à la racine "
        "de BRIXIA."
    )


def _load_gui_config():
    """Charge explicitement la configuration de BRIXIA."""

    module_name = "_brixia_gui_config"

    if module_name in sys.modules:
        return sys.modules[module_name]

    spec = importlib.util.spec_from_file_location(
        module_name,
        GUI_CONFIG_PATH,
    )

    if spec is None or spec.loader is None:
        raise ImportError(
            "Impossible de charger la configuration de BRIXIA."
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module

    try:
        spec.loader.exec_module(module)

    except Exception:
        sys.modules.pop(module_name, None)
        raise

    return module


_gui_config = _load_gui_config()

if not hasattr(_gui_config, "SIMULATOR_ROOT"):
    raise ImportError(
        "SIMULATOR_ROOT est absent du config.py de BRIXIA."
    )

SIMULATOR_ROOT = Path(
    _gui_config.SIMULATOR_ROOT
).expanduser().resolve()


# ============================================================
# 2. CONFIGURATION DU SIMULATEUR
# ============================================================

_SIMULATOR_CONFIG_PATH = SIMULATOR_ROOT / "config.py"
_SIMULATOR_CONFIG = None

# Les changements de sys.path et sys.modules sont globaux.
# Le verrou évite les interférences entre appels concurrents
# effectués par ce connecteur.
_SIMULATOR_LOCK = RLock()


def _load_simulator_config():
    """
    Charge explicitement le config.py du simulateur.

    La configuration est conservée sous un nom de module
    spécifique pour éviter les conflits avec celle de BRIXIA.
    """

    global _SIMULATOR_CONFIG

    if _SIMULATOR_CONFIG is not None:
        return _SIMULATOR_CONFIG

    if not _SIMULATOR_CONFIG_PATH.is_file():
        raise FileNotFoundError(
            "Le fichier config.py du simulateur est introuvable : "
            f"{_SIMULATOR_CONFIG_PATH}"
        )

    module_name = "_brixia_simulator_config"

    spec = importlib.util.spec_from_file_location(
        module_name,
        _SIMULATOR_CONFIG_PATH,
    )

    if spec is None or spec.loader is None:
        raise ImportError(
            "Impossible de charger le config.py du simulateur."
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module

    try:
        spec.loader.exec_module(module)

    except Exception:
        sys.modules.pop(module_name, None)
        raise

    _SIMULATOR_CONFIG = module

    return _SIMULATOR_CONFIG


# ============================================================
# 3. ENVIRONNEMENT TEMPORAIRE DU SIMULATEUR
# ============================================================

@contextmanager
def _simulator_environment() -> Iterator[None]:
    """
    Active temporairement l'environnement scientifique.

    Pendant cette opération :
    - Le dossier du simulateur est prioritaire dans sys.path.
    - sys.modules['config'] désigne la configuration scientifique.
    - Les modules scientifiques utilisent leur configuration.

    À la sortie :
    - L'ancien module config est restauré.
    - L'ancien sys.path est restauré.
    """

    with _SIMULATOR_LOCK:

        root = SIMULATOR_ROOT

        if not root.is_dir():
            raise FileNotFoundError(
                "Le dossier du simulateur est introuvable : "
                f"{root}"
            )

        simulator_config = _load_simulator_config()

        previous_config = sys.modules.get("config")
        config_was_loaded = "config" in sys.modules

        previous_sys_path = sys.path[:]

        try:
            # Activer la configuration scientifique.
            sys.modules["config"] = simulator_config

            # Donner la priorité au simulateur.
            root_string = str(root)

            sys.path[:] = [
                path
                for path in sys.path
                if path != root_string
            ]

            sys.path.insert(0, root_string)

            importlib.invalidate_caches()

            yield

        finally:
            # Restaurer la configuration précédente.
            if config_was_loaded:
                sys.modules["config"] = previous_config
            else:
                sys.modules.pop("config", None)

            # Restaurer exactement les chemins précédents.
            sys.path[:] = previous_sys_path


# ============================================================
# 4. GESTION DES CHEMINS
# ============================================================

def get_simulator_root() -> Path:
    """Retourne le chemin absolu du simulateur scientifique."""

    return SIMULATOR_ROOT


def check_simulator_available() -> bool:
    """
    Vérifie la présence du simulateur et de ses modules requis.

    Cette fonction vérifie les fichiers, sans importer
    ni exécuter les calculs scientifiques.
    """

    root = get_simulator_root()

    required_paths = [
        root / "config.py",
        root / "scenarios" / "base_case.py",
        root / "scenarios" / "sensitivity.py",
        root / "scenarios" / "optimization.py",
        root / "results" / "report_generator.py",
        root / "results" / "plot_generator.py",
    ]

    return (
        root.is_dir()
        and all(path.is_file() for path in required_paths)
    )


def _normalize_paths(paths: Any) -> list[Path]:
    """
    Normalise les chemins retournés par les générateurs.

    Accepte :
    - None ;
    - un chemin unique ;
    - une liste ou un tuple de chemins.

    Retourne toujours une liste de Path.
    """

    if paths is None:
        return []

    if isinstance(paths, (str, Path)):
        paths = [paths]

    elif not isinstance(paths, (list, tuple, set)):
        try:
            paths = list(paths)
        except TypeError as exc:
            raise TypeError(
                "Le générateur doit retourner un chemin "
                "ou une collection de chemins."
            ) from exc

    normalized = []

    for path in paths:
        if path is None:
            continue

        normalized.append(
            Path(path).expanduser().resolve()
        )

    return normalized


def _normalize_single_path(path: Any) -> Path:
    """Convertit un chemin unique en Path absolu."""

    if path is None:
        raise ValueError(
            "Le générateur n'a retourné aucun chemin de fichier."
        )

    return Path(path).expanduser().resolve()


# ============================================================
# 5. CHARGEMENT DES MODULES SCIENTIFIQUES
# ============================================================

def _load_module(module_name: str):
    """
    Importe un module dans l'environnement scientifique.

    Les modules déjà chargés sont réutilisés afin de préserver
    l'identité des classes et des objets scientifiques.

    Un contrôle de provenance évite de réutiliser par erreur
    un module homonyme provenant d'un autre dossier.
    """

    if not module_name or not isinstance(module_name, str):
        raise ValueError("Nom de module scientifique invalide.")

    try:
        with _simulator_environment():

            module = importlib.import_module(module_name)

            module_file = getattr(module, "__file__", None)

            if module_file is not None:
                module_path = Path(module_file).resolve()

                try:
                    module_path.relative_to(SIMULATOR_ROOT)
                except ValueError as exc:
                    raise ImportError(
                        f"Le module '{module_name}' provient de "
                        f"'{module_path}' et non du simulateur "
                        f"'{SIMULATOR_ROOT}'."
                    ) from exc

            return module

    except Exception as exc:
        raise ImportError(
            f"Impossible de charger le module '{module_name}'.\n"
            "Vérifiez les fichiers du simulateur, ses dépendances "
            "et ses éventuels conflits de noms.\n"
            f"Détail : {exc}"
        ) from exc


def _call_simulator(
    module_name: str,
    function_name: str,
    *args,
    **kwargs,
):
    """
    Charge un module et exécute une de ses fonctions.

    L'environnement scientifique reste actif pendant toute
    l'exécution de la fonction.
    """

    with _simulator_environment():

        module = _load_module(module_name)

        if not hasattr(module, function_name):
            raise AttributeError(
                f"La fonction '{function_name}' est absente "
                f"du module '{module_name}'."
            )

        function = getattr(module, function_name)

        if not callable(function):
            raise TypeError(
                f"'{function_name}' existe dans '{module_name}', "
                "mais n'est pas appelable."
            )

        return function(*args, **kwargs)


# ============================================================
# 6. CAS DE BASE
# ============================================================

def get_default_inputs():
    """Charge les paramètres par défaut du cas de base."""

    return _call_simulator(
        "scenarios.base_case",
        "load_base_case_inputs",
    )


def get_input_class():
    """Retourne la classe BaseCaseInputs."""

    module = _load_module("scenarios.base_case")

    if not hasattr(module, "BaseCaseInputs"):
        raise AttributeError(
            "La classe BaseCaseInputs est introuvable "
            "dans scenarios.base_case."
        )

    input_class = module.BaseCaseInputs

    if not isinstance(input_class, type):
        raise TypeError(
            "BaseCaseInputs n'est pas une classe Python valide."
        )

    return input_class


def run_base_simulation(inputs=None):
    """
    Exécute la simulation principale.

    Parameters
    ----------
    inputs :
        Instance de BaseCaseInputs.
        Si None, le simulateur utilise ses paramètres par défaut.

    Returns
    -------
    BaseCaseResult
        Résultats de la simulation du cas de base.
    """

    return _call_simulator(
        "scenarios.base_case",
        "run_base_case",
        inputs,
    )


# ============================================================
# 7. ANALYSE DE SENSIBILITÉ
# ============================================================

def get_sensitivity_config():
    """Charge la configuration de l'analyse de sensibilité."""

    return _call_simulator(
        "scenarios.sensitivity",
        "load_sensitivity_config",
    )


def run_sensitivity(
    inputs=None,
    sensitivity_config=None,
):
    """Lance l'analyse de sensibilité."""

    return _call_simulator(
        "scenarios.sensitivity",
        "run_sensitivity_analysis",
        base_inputs=inputs,
        config=sensitivity_config,
    )


def export_sensitivity_results(
    result,
    filepath=None,
) -> Path:
    """Exporte les résultats de sensibilité au format CSV."""

    if filepath is None:
        exported_path = _call_simulator(
            "scenarios.sensitivity",
            "export_sensitivity_csv",
            result,
        )
    else:
        exported_path = _call_simulator(
            "scenarios.sensitivity",
            "export_sensitivity_csv",
            result,
            filepath=filepath,
        )

    return _normalize_single_path(exported_path)


# ============================================================
# 8. OPTIMISATION
# ============================================================

def get_optimization_config(
    objective="maximize_sucrose_recovery",
):
    """
    Charge la configuration de l'optimisation.

    Objectifs disponibles :
    - maximize_sucrose_recovery
    - minimize_thermal_duty
    """

    return _call_simulator(
        "scenarios.optimization",
        "load_optimization_config",
        objective=objective,
    )


def run_optimization(
    inputs=None,
    optimization_config=None,
):
    """Lance l'optimisation du procédé."""

    return _call_simulator(
        "scenarios.optimization",
        "run_optimization",
        base_inputs=inputs,
        config=optimization_config,
    )


# ============================================================
# 9. GÉNÉRATION DES RAPPORTS
# ============================================================

def create_base_case_report(result) -> Path:
    """Génère le rapport du cas de base."""

    path = _call_simulator(
        "results.report_generator",
        "generate_base_case_report",
        result,
    )

    return _normalize_single_path(path)


def create_sensitivity_report(result) -> Path:
    """Génère le rapport d'analyse de sensibilité."""

    path = _call_simulator(
        "results.report_generator",
        "generate_sensitivity_report",
        result,
    )

    return _normalize_single_path(path)


def create_optimization_report(result) -> Path:
    """Génère le rapport d'optimisation."""

    path = _call_simulator(
        "results.report_generator",
        "generate_optimization_report",
        result,
    )

    return _normalize_single_path(path)


def create_complete_report(
    results: dict[str, Any],
) -> Path:
    """Génère un rapport regroupant plusieurs résultats."""

    path = _call_simulator(
        "results.report_generator",
        "generate_complete_report",
        results,
    )

    return _normalize_single_path(path)


def get_generated_reports() -> list[Path]:
    """Retourne la liste des rapports déjà générés."""

    paths = _call_simulator(
        "results.report_generator",
        "list_generated_reports",
    )

    return _normalize_paths(paths)


# ============================================================
# 10. GÉNÉRATION DES GRAPHIQUES SCIENTIFIQUES
# ============================================================

def create_all_plots(
    base_case_result=None,
    sensitivity_result=None,
    optimization_result=None,
) -> list[Path]:
    """
    Génère les graphiques disponibles à partir des résultats fournis.

    Les images sont enregistrées dans results/figures
    du simulateur scientifique.
    """

    paths = _call_simulator(
        "results.plot_generator",
        "generate_all_plots",
        base_case_result=base_case_result,
        sensitivity_result=sensitivity_result,
        optimization_result=optimization_result,
    )

    return _normalize_paths(paths)


def get_generated_figures() -> list[Path]:
    """Retourne les figures déjà enregistrées."""

    paths = _call_simulator(
        "results.plot_generator",
        "list_generated_figures",
    )

    return _normalize_paths(paths)


# ============================================================
# 11. ACCÈS AUX DOSSIERS DE RÉSULTATS
# ============================================================

def get_reports_directory() -> Path:
    """Retourne le dossier des rapports du simulateur."""

    return (
        get_simulator_root()
        / "results"
        / "reports"
    )


def get_figures_directory() -> Path:
    """Retourne le dossier des figures du simulateur."""

    return (
        get_simulator_root()
        / "results"
        / "figures"
    )


def get_tables_directory() -> Path:
    """Retourne le dossier des tableaux du simulateur."""

    return (
        get_simulator_root()
        / "results"
        / "tables"
    )


# ============================================================
# 12. INFORMATIONS SUR LE CONNECTEUR
# ============================================================

def get_connector_status() -> dict[str, Any]:
    """Retourne un diagnostic de la connexion GUI-simulateur."""

    root = get_simulator_root()

    available = check_simulator_available()

    return {
        "gui_connector": "OK",
        "simulator_available": available,
        "simulator_root": str(root),
        "simulator_config": str(_SIMULATOR_CONFIG_PATH),
        "gui_config": str(GUI_CONFIG_PATH),
        "reports_directory": str(get_reports_directory()),
        "figures_directory": str(get_figures_directory()),
        "tables_directory": str(get_tables_directory()),
    }
