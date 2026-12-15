
"""
config.py
=========

Configuration scientifique centrale de SUGAR PROCESS SIMULATOR.

Projet :
Performance énergétique d'une sucrerie industrielle :
- Concentration d'une liqueur sucrée industrielle.
- Évaporation à multiples effets.
- Cristallisation avancée du saccharose sous vide.

Version Python recommandée : 3.11+

Ce module définit exclusivement les paramètres du procédé.
Les modèles physiques et les solveurs sont implémentés dans
des modules séparés.

UNITES
------
Débits massiques       : kg/h
Températures           : degC
Pressions              : MPa absolus
Fractions massiques    : kg/kg
Enthalpies             : kJ/kg
Puissances             : kW
Surfaces               : m2
Temps                  : s
Longueurs              : m
Vitesses de croissance : m/s

IMPORTANT
---------
Les données par défaut sont illustratives.
Elles ne constituent pas des données industrielles certifiées.
Les paramètres cinétiques doivent être calibrés expérimentalement.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional
from copy import deepcopy


# ============================================================
# 1. INFORMATIONS GENERALES
# ============================================================

PROJECT_NAME = "SUGAR PROCESS SIMULATOR"
PROJECT_VERSION = "1.0.0"
PYTHON_VERSION = "3.11"

PROJECT_DESCRIPTION = (
    "Simulation scientifique de la concentration d'une liqueur "
    "sucrée industrielle par évaporation multi-effets et de la "
    "cristallisation sous vide du saccharose."
)


# ============================================================
# 2. CONSTANTES PHYSIQUES ET CONVENTIONS
# ============================================================

GRAVITY = 9.80665                    # m/s2

WATER_MOLAR_MASS = 18.01528          # kg/kmol
SUCROSE_MOLAR_MASS = 342.2965        # kg/kmol

UNIVERSAL_GAS_CONSTANT = 8.314462618 # J/(mol.K)

REFERENCE_TEMPERATURE = 25.0         # degC
REFERENCE_PRESSURE = 0.101325        # MPa abs

MIN_EFFECTS = 2
MAX_EFFECTS = 8

DEFAULT_RELATIVE_TOLERANCE = 1e-5
DEFAULT_ABSOLUTE_TOLERANCE = 1e-8


# ============================================================
# 3. MATIERE PREMIERE : LIQUEUR SUCREE INDUSTRIELLE
# ============================================================

@dataclass
class FeedConfig:
    """
    Composition et conditions de la liqueur industrielle.

    Les fractions sont rapportées à la masse totale.

    Constituants :
        water
        sucrose
        reducing_sugars
        soluble_non_sugars
        insoluble_solids
    """

    name: str = "Liqueur sucrée industrielle"

    mass_flow: float = 10_000.0       # kg/h
    temperature: float = 80.0         # degC
    pressure: float = 0.20            # MPa abs

    water_fraction: float = 0.30
    sucrose_fraction: float = 0.60
    reducing_sugars_fraction: float = 0.02
    soluble_non_sugars_fraction: float = 0.08
    insoluble_solids_fraction: float = 0.00

    @property
    def composition_sum(self) -> float:
        return (
            self.water_fraction
            + self.sucrose_fraction
            + self.reducing_sugars_fraction
            + self.soluble_non_sugars_fraction
            + self.insoluble_solids_fraction
        )

    @property
    def soluble_solids_fraction(self) -> float:
        return (
            self.sucrose_fraction
            + self.reducing_sugars_fraction
            + self.soluble_non_sugars_fraction
        )

    @property
    def dry_matter_fraction(self) -> float:
        return (
            self.sucrose_fraction
            + self.reducing_sugars_fraction
            + self.soluble_non_sugars_fraction
            + self.insoluble_solids_fraction
        )

    @property
    def sucrose_purity(self) -> float:
        if self.soluble_solids_fraction <= 0:
            return 0.0

        return (
            self.sucrose_fraction
            / self.soluble_solids_fraction
        )

    def component_flows(self) -> dict:
        return {
            "water": self.mass_flow * self.water_fraction,
            "sucrose": self.mass_flow * self.sucrose_fraction,
            "reducing_sugars": (
                self.mass_flow * self.reducing_sugars_fraction
            ),
            "soluble_non_sugars": (
                self.mass_flow * self.soluble_non_sugars_fraction
            ),
            "insoluble_solids": (
                self.mass_flow * self.insoluble_solids_fraction
            ),
        }


# ============================================================
# 4. BATTERIE D'EVAPORATION
# ============================================================

@dataclass
class EvaporationConfig:
    """
    Paramètres généraux de la batterie multi-effets.

    Les configurations disponibles sont :
        forward_feed
        backward_feed
        mixed_feed
        parallel_feed

    Le nombre d'effets est configurable entre 2 et 8.
    """

    number_of_effects: int = 4

    feed_configuration: str = "forward_feed"

    steam_pressure: float = 0.35       # MPa abs

    steam_temperature: Optional[float] = None  # degC

    last_effect_pressure: float = 0.020  # MPa abs

    target_soluble_solids_fraction: float = 0.65

    # Valeurs indicatives de U, en W/(m2.K)
    heat_transfer_coefficients: list = field(
        default_factory=lambda: [
            1800.0, 1600.0, 1400.0, 1200.0
        ]
    )

    heat_loss_fraction: float = 0.03

    thermal_distribution: str = "equal_area"

    vapor_reuse: bool = True

    boiling_point_elevation_model: str = "empirical"

    minimum_temperature_difference: float = 3.0  # K

    fouling_resistance: float = 0.0001  # m2.K/W


# ============================================================
# 5. CRISTALLISATION AVANCEE
# ============================================================

@dataclass
class CrystallizationConfig:
    """
    Paramètres du cristalliseur sous vide.

    Le modèle avancé prévoit :
        - Equilibre solide-liquide.
        - Sursaturation.
        - Nucléation primaire et secondaire.
        - Croissance cristalline.
        - Bilan des cristaux.
        - Bilan énergétique.
        - Bilan de population cristalline.

    Les constantes cinétiques ne sont pas inventées.
    """

    model_type: str = "advanced"

    temperature: float = 65.0          # degC
    pressure: float = 0.020            # MPa abs

    residence_time: float = 3600.0     # s

    target_supersaturation: float = 1.15

    target_crystal_fraction: float = 0.45

    target_sucrose_recovery: float = 0.85

    seed_crystal_mass_flow: float = 0.0  # kg/h

    seed_mean_size: float = 100e-6       # m

    # Constantes cinétiques à déterminer expérimentalement.
    growth_rate_constant: Optional[float] = None
    growth_order: Optional[float] = None

    nucleation_rate_constant: Optional[float] = None
    nucleation_order: Optional[float] = None

    activation_energy_growth: Optional[float] = None  # J/mol

    interfacial_tension: Optional[float] = None       # N/m

    crystal_density: float = 1587.0  # kg/m3, indicatif

    nucleation_model: str = "secondary"

    growth_model: str = "power_law"

    population_balance_enabled: bool = True


# ============================================================
# 6. PARAMETRES DES SOLVEURS
# ============================================================

@dataclass
class SolverConfig:

    method: str = "hybr"

    maximum_iterations: int = 1000

    relative_tolerance: float = 1e-8

    absolute_tolerance: float = 1e-10

    residual_tolerance: float = 1e-7

    finite_difference_step: float = 1e-6

    use_scaling: bool = True

    verbose: bool = True


# ============================================================
# 7. VALIDATION SCIENTIFIQUE
# ============================================================

@dataclass
class ValidationConfig:

    mass_balance_tolerance: float = 1e-5

    energy_balance_tolerance: float = 1e-3

    composition_tolerance: float = 1e-8

    check_temperature_limits: bool = True

    check_pressure_limits: bool = True

    check_positive_flows: bool = True

    check_composition: bool = True

    check_energy_closure: bool = True

    check_mass_closure: bool = True

    reference_comparison_enabled: bool = True


# ============================================================
# 8. CONFIGURATION GLOBALE
# ============================================================

@dataclass
class ProcessConfig:

    feed: FeedConfig = field(default_factory=FeedConfig)

    evaporation: EvaporationConfig = field(
        default_factory=EvaporationConfig
    )

    crystallization: CrystallizationConfig = field(
        default_factory=CrystallizationConfig
    )

    solver: SolverConfig = field(default_factory=SolverConfig)

    validation: ValidationConfig = field(
        default_factory=ValidationConfig
    )

    scenario_name: str = "Industrial reference scenario"

    description: str = (
        "Liqueur sucrée industrielle, évaporation multi-effets "
        "et cristallisation avancée sous vide."
    )


# ============================================================
# 9. VALIDATION DE LA MATIERE PREMIERE
# ============================================================

def validate_feed(config: FeedConfig) -> None:

    if config.mass_flow <= 0:
        raise ValueError("Débit d'alimentation non positif.")

    if config.temperature < 0:
        raise ValueError("Température d'alimentation invalide.")

    if config.pressure <= 0:
        raise ValueError("Pression absolue invalide.")

    fractions = [
        config.water_fraction,
        config.sucrose_fraction,
        config.reducing_sugars_fraction,
        config.soluble_non_sugars_fraction,
        config.insoluble_solids_fraction,
    ]

    if any(not 0 <= value <= 1 for value in fractions):
        raise ValueError("Fraction massique hors limites.")

    if abs(config.composition_sum - 1.0) > 1e-8:
        raise ValueError(
            f"Fermeture de composition incorrecte : "
            f"{config.composition_sum:.10f}"
        )


# ============================================================
# 10. VALIDATION DE L'EVAPORATION
# ============================================================

def validate_evaporation(config: EvaporationConfig) -> None:

    if not MIN_EFFECTS <= config.number_of_effects <= MAX_EFFECTS:
        raise ValueError(
            f"Nombre d'effets autorisé : {MIN_EFFECTS} à {MAX_EFFECTS}."
        )

    valid_configurations = {
        "forward_feed",
        "backward_feed",
        "mixed_feed",
        "parallel_feed",
    }

    if config.feed_configuration not in valid_configurations:
        raise ValueError("Configuration d'alimentation inconnue.")

    if config.steam_pressure <= 0:
        raise ValueError("Pression de vapeur invalide.")

    if config.last_effect_pressure <= 0:
        raise ValueError("Pression du dernier effet invalide.")

    if config.last_effect_pressure >= config.steam_pressure:
        raise ValueError(
            "La pression du dernier effet doit être inférieure "
            "à la pression de vapeur."
        )

    if not 0 < config.target_soluble_solids_fraction < 1:
        raise ValueError("Concentration cible invalide.")

    if not 0 <= config.heat_loss_fraction < 1:
        raise ValueError("Pertes thermiques invalides.")

    if config.minimum_temperature_difference <= 0:
        raise ValueError("Différence minimale de température invalide.")

    if config.fouling_resistance < 0:
        raise ValueError("Résistance d'encrassement invalide.")

    if (
        len(config.heat_transfer_coefficients)
        != config.number_of_effects
    ):
        raise ValueError(
            "Le nombre de coefficients U doit correspondre "
            "au nombre d'effets."
        )

    if any(
        value <= 0
        for value in config.heat_transfer_coefficients
    ):
        raise ValueError("Coefficient U non positif.")


# ============================================================
# 11. VALIDATION DE LA CRISTALLISATION
# ============================================================

def validate_crystallization(
    config: CrystallizationConfig
) -> None:

    if config.model_type not in {"simple", "advanced"}:
        raise ValueError("Modèle de cristallisation inconnu.")

    if config.temperature <= 0:
        raise ValueError("Température de cristallisation invalide.")

    if config.pressure <= 0:
        raise ValueError("Pression de cristallisation invalide.")

    if config.residence_time <= 0:
        raise ValueError("Temps de séjour invalide.")

    if config.target_supersaturation <= 1:
        raise ValueError("La sursaturation doit être supérieure à 1.")

    if not 0 < config.target_crystal_fraction < 1:
        raise ValueError("Fraction cristalline invalide.")

    if not 0 < config.target_sucrose_recovery <= 1:
        raise ValueError("Taux de récupération invalide.")

    if config.seed_crystal_mass_flow < 0:
        raise ValueError("Débit de semence négatif.")

    if config.seed_mean_size <= 0:
        raise ValueError("Taille des semences invalide.")

    if config.crystal_density <= 0:
        raise ValueError("Masse volumique des cristaux invalide.")

    optional_positive = {
        "growth_rate_constant": config.growth_rate_constant,
        "growth_order": config.growth_order,
        "nucleation_rate_constant": config.nucleation_rate_constant,
        "nucleation_order": config.nucleation_order,
        "activation_energy_growth": config.activation_energy_growth,
        "interfacial_tension": config.interfacial_tension,
    }

    for name, value in optional_positive.items():

        if value is not None and value <= 0:
            raise ValueError(
                f"Le paramètre {name} doit être positif."
            )


# ============================================================
# 12. VALIDATION DU SOLVEUR
# ============================================================

def validate_solver(config: SolverConfig) -> None:

    if config.maximum_iterations <= 0:
        raise ValueError("Nombre d'itérations invalide.")

    if config.relative_tolerance <= 0:
        raise ValueError("Tolérance relative invalide.")

    if config.absolute_tolerance <= 0:
        raise ValueError("Tolérance absolue invalide.")

    if config.residual_tolerance <= 0:
        raise ValueError("Tolérance du résidu invalide.")


# ============================================================
# 13. VALIDATION GENERALE
# ============================================================

def validate_config(config: ProcessConfig) -> None:

    validate_feed(config.feed)

    validate_evaporation(config.evaporation)

    validate_crystallization(config.crystallization)

    validate_solver(config.solver)

    if (
        config.evaporation.feed_configuration == "forward_feed"
        and config.feed.pressure
        <= config.evaporation.last_effect_pressure
    ):
        raise ValueError(
            "Vérifier la pression d'alimentation pour "
            "la configuration forward_feed."
        )

    print("Configuration scientifique validée.")


# ============================================================
# 14. MODIFICATION DU NOMBRE D'EFFETS
# ============================================================

def set_number_of_effects(
    config: ProcessConfig,
    number: int
) -> None:

    if not MIN_EFFECTS <= number <= MAX_EFFECTS:
        raise ValueError(
            f"Le nombre d'effets doit être entre "
            f"{MIN_EFFECTS} et {MAX_EFFECTS}."
        )

    config.evaporation.number_of_effects = number

    # Coefficients indicatifs à calibrer.
    config.evaporation.heat_transfer_coefficients = [
        max(500.0, 1800.0 - 200.0 * i)
        for i in range(number)
    ]

    validate_evaporation(config.evaporation)


# ============================================================
# 15. CREATION ET COPIE DE CONFIGURATION
# ============================================================

def create_default_config() -> ProcessConfig:

    config = ProcessConfig()

    return config


def clone_config(config: ProcessConfig) -> ProcessConfig:

    return deepcopy(config)


def config_to_dict(config: ProcessConfig) -> dict:

    return asdict(config)


# ============================================================
# 16. CONFIGURATION PRINCIPALE
# ============================================================

DEFAULT_CONFIG = create_default_config()


# ============================================================
# 17. EXECUTION INDEPENDANTE
# ============================================================

if __name__ == "__main__":

    print("=" * 70)
    print(PROJECT_NAME)
    print("=" * 70)

    print(f"Version : {PROJECT_VERSION}")
    print(f"Python recommandé : {PYTHON_VERSION}")

    print("\nMATIERE PREMIERE")
    print("-" * 70)

    feed = DEFAULT_CONFIG.feed

    print(f"Débit : {feed.mass_flow:.2f} kg/h")
    print(f"Température : {feed.temperature:.2f} °C")
    print(f"Pression : {feed.pressure:.5f} MPa abs")
    print(
        f"Matières solubles : "
        f"{feed.soluble_solids_fraction * 100:.2f} %"
    )
    print(
        f"Pureté apparente : "
        f"{feed.sucrose_purity * 100:.2f} %"
    )

    print("\nEVAPORATION")
    print("-" * 70)

    evaporation = DEFAULT_CONFIG.evaporation

    print(f"Nombre d'effets : {evaporation.number_of_effects}")
    print(f"Configuration : {evaporation.feed_configuration}")
    print(f"Pression vapeur : {evaporation.steam_pressure:.4f} MPa abs")
    print(
        f"Pression dernier effet : "
        f"{evaporation.last_effect_pressure:.4f} MPa abs"
    )

    print("\nCRISTALLISATION")
    print("-" * 70)

    crystal = DEFAULT_CONFIG.crystallization

    print(f"Modèle : {crystal.model_type}")
    print(f"Température : {crystal.temperature:.2f} °C")
    print(f"Pression : {crystal.pressure:.4f} MPa abs")
    print(
        f"Sursaturation cible : "
        f"{crystal.target_supersaturation:.3f}"
    )

    print("\nVALIDATION")
    print("-" * 70)

    validate_config(DEFAULT_CONFIG)

    print("\nConfiguration prête.")
