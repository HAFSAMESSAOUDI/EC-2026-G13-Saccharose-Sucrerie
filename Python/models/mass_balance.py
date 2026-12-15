
"""
models/mass_balance.py
============================================================

SUGAR PROCESS SIMULATOR
Module scientifique des bilans massiques.

Fonctions principales
---------------------
1. Représentation des flux de matière.
2. Validation des compositions et des débits.
3. Bilans massiques globaux.
4. Bilans massiques par constituant.
5. Conversion de la configuration en flux d'alimentation.
6. Calcul de l'évaporation nécessaire.
7. Bilan massique d'un effet d'évaporation.
8. Bilan massique d'une batterie multi-effets.
9. Bilan massique du cristalliseur.
10. Bilan massique global du procédé.
11. Vérification de la fermeture des bilans.
12. Génération de rapports.

Constituants
------------
- water
- sucrose
- reducing_sugars
- soluble_non_sugars
- insoluble_solids

Conventions
-----------
Débit massique : kg/h
Température   : °C
Pression      : MPa absolus
Fractions     : kg/kg

Important
---------
Ce module traite les bilans de matière uniquement.

Il ne réalise pas les calculs thermodynamiques, les calculs
de transfert thermique ou les équilibres de solubilité.

Les modèles physiques correspondants sont développés
dans les modules spécialisés du projet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Mapping
import math


# ============================================================
# 1. CONSTANTES
# ============================================================

COMPONENTS = (
    "water",
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
    "insoluble_solids",
)

SOLUBLE_COMPONENTS = (
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
)

NONVOLATILE_COMPONENTS = (
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
    "insoluble_solids",
)

DEFAULT_TOLERANCE = 1e-8
DEFAULT_CLOSURE_TOLERANCE = 1e-6
NUMERICAL_EPSILON = 1e-12


# ============================================================
# 2. EXCEPTIONS PERSONNALISÉES
# ============================================================

class MassBalanceError(Exception):
    """Erreur générale liée aux bilans massiques."""


class CompositionError(MassBalanceError):
    """Erreur liée à une composition massique incorrecte."""


class FlowRateError(MassBalanceError):
    """Erreur liée à un débit massique incorrect."""


class BalanceClosureError(MassBalanceError):
    """Erreur lorsque le bilan massique ne ferme pas."""


class ConfigurationError(MassBalanceError):
    """Erreur liée à une configuration de procédé incorrecte."""


# ============================================================
# 3. FONCTIONS DE VALIDATION
# ============================================================

def _finite_number(value, name: str) -> float:
    """Convertit une valeur en float et vérifie sa finitude."""

    if isinstance(value, bool):
        raise MassBalanceError(
            f"{name} doit être une valeur numérique."
        )

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise MassBalanceError(
            f"{name} doit être une valeur numérique."
        ) from exc

    if not math.isfinite(result):
        raise MassBalanceError(
            f"{name} doit être une valeur finie."
        )

    return result


def validate_tolerance(tolerance: float) -> float:
    """Vérifie une tolérance numérique strictement positive."""

    tolerance = _finite_number(tolerance, "tolerance")

    if tolerance <= 0:
        raise MassBalanceError(
            "La tolérance doit être strictement positive."
        )

    return tolerance


def validate_nonnegative(value, name: str) -> float:
    """Vérifie qu'une grandeur est positive ou nulle."""

    value = _finite_number(value, name)

    if value < 0:
        raise MassBalanceError(
            f"{name} ne peut pas être négatif : {value}."
        )

    return value


def validate_positive(value, name: str) -> float:
    """Vérifie qu'une grandeur est strictement positive."""

    value = _finite_number(value, name)

    if value <= 0:
        raise MassBalanceError(
            f"{name} doit être strictement positif."
        )

    return value


def validate_fraction(value, name: str) -> float:
    """Vérifie qu'une fraction appartient à [0, 1]."""

    value = _finite_number(value, name)

    if not 0.0 <= value <= 1.0:
        raise CompositionError(
            f"{name} doit appartenir à [0, 1]. "
            f"Valeur reçue : {value}."
        )

    return value


def safe_relative_error(
    difference: float,
    reference: float,
) -> float:
    """Calcule une erreur relative sans division par zéro."""

    difference = abs(_finite_number(difference, "difference"))
    reference = abs(_finite_number(reference, "reference"))

    if reference <= NUMERICAL_EPSILON:
        return 0.0 if difference <= NUMERICAL_EPSILON else math.inf

    return difference / reference


def _read_config(config, attribute: str, default=None):
    """Lit un attribut d'un objet de configuration."""

    if isinstance(config, Mapping):
        return config.get(attribute, default)

    return getattr(config, attribute, default)


# ============================================================
# 4. REPRÉSENTATION DES FLUX
# ============================================================

@dataclass
class MaterialStream:
    """
    Représente un flux de matière.

    Paramètres
    ----------
    name:
        Nom du flux.

    mass_flow:
        Débit massique total en kg/h.

    composition:
        Fractions massiques des constituants.

    temperature:
        Température en °C.

    pressure:
        Pression absolue en MPa.

    Notes
    -----
    La somme des fractions massiques doit être égale à 1.

    Les fractions de composition sont définies sur la masse
    totale du flux.
    """

    name: str

    mass_flow: float

    composition: dict[str, float]

    temperature: Optional[float] = None

    pressure: Optional[float] = None

    metadata: dict = field(default_factory=dict)

    def __post_init__(self):

        if not isinstance(self.name, str) or not self.name.strip():
            raise MassBalanceError(
                "Le nom du flux doit être une chaîne non vide."
            )

        self.mass_flow = validate_nonnegative(
            self.mass_flow,
            f"Débit du flux {self.name}",
        )

        if not isinstance(self.composition, Mapping):
            raise CompositionError(
                "La composition doit être un dictionnaire."
            )

        composition = {}

        for component in COMPONENTS:

            value = self.composition.get(component, 0.0)

            composition[component] = validate_fraction(
                value,
                f"Fraction massique {component}",
            )

        unknown_components = (
            set(self.composition.keys()) - set(COMPONENTS)
        )

        if unknown_components:
            raise CompositionError(
                "Constituants inconnus : "
                f"{sorted(unknown_components)}"
            )

        total_fraction = sum(composition.values())

        if not math.isclose(
            total_fraction,
            1.0,
            rel_tol=0.0,
            abs_tol=DEFAULT_TOLERANCE,
        ):
            raise CompositionError(
                f"La somme des fractions massiques du flux "
                f"{self.name} vaut {total_fraction:.12f}, "
                "au lieu de 1."
            )

        self.composition = composition

        if self.temperature is not None:
            self.temperature = _finite_number(
                self.temperature,
                "Température",
            )

        if self.pressure is not None:
            self.pressure = validate_positive(
                self.pressure,
                "Pression absolue",
            )

    @property
    def component_flows(self) -> dict[str, float]:
        """Débits massiques individuels en kg/h."""

        return {
            component: self.mass_flow * fraction
            for component, fraction in self.composition.items()
        }

    @property
    def water_flow(self) -> float:
        return self.component_flows["water"]

    @property
    def sucrose_flow(self) -> float:
        return self.component_flows["sucrose"]

    @property
    def reducing_sugars_flow(self) -> float:
        return self.component_flows["reducing_sugars"]

    @property
    def soluble_non_sugars_flow(self) -> float:
        return self.component_flows["soluble_non_sugars"]

    @property
    def insoluble_solids_flow(self) -> float:
        return self.component_flows["insoluble_solids"]

    @property
    def soluble_solids_flow(self) -> float:
        return sum(
            self.component_flows[c]
            for c in SOLUBLE_COMPONENTS
        )

    @property
    def total_solids_flow(self) -> float:
        return sum(
            self.component_flows[c]
            for c in NONVOLATILE_COMPONENTS
        )

    @property
    def dry_matter_fraction(self) -> float:
        if self.mass_flow <= NUMERICAL_EPSILON:
            return 0.0

        return self.total_solids_flow / self.mass_flow

    @property
    def soluble_solids_fraction(self) -> float:
        if self.mass_flow <= NUMERICAL_EPSILON:
            return 0.0

        return self.soluble_solids_flow / self.mass_flow

    @property
    def sucrose_purity(self) -> float:
        if self.soluble_solids_flow <= NUMERICAL_EPSILON:
            return 0.0

        return self.sucrose_flow / self.soluble_solids_flow

    def copy(self, name: Optional[str] = None) -> "MaterialStream":
        """Crée une copie indépendante du flux."""

        return MaterialStream(
            name=name or self.name,
            mass_flow=self.mass_flow,
            composition=dict(self.composition),
            temperature=self.temperature,
            pressure=self.pressure,
            metadata=dict(self.metadata),
        )

    def to_dict(self) -> dict:
        """Convertit le flux en dictionnaire exploitable."""

        return {
            "name": self.name,
            "mass_flow_kg_h": self.mass_flow,
            "composition": dict(self.composition),
            "component_flows_kg_h": self.component_flows,
            "water_flow_kg_h": self.water_flow,
            "sucrose_flow_kg_h": self.sucrose_flow,
            "soluble_solids_flow_kg_h": self.soluble_solids_flow,
            "total_solids_flow_kg_h": self.total_solids_flow,
            "soluble_solids_fraction": self.soluble_solids_fraction,
            "dry_matter_fraction": self.dry_matter_fraction,
            "sucrose_purity": self.sucrose_purity,
            "temperature_C": self.temperature,
            "pressure_MPa_abs": self.pressure,
        }


# ============================================================
# 5. STRUCTURES DE RÉSULTATS
# ============================================================

@dataclass
class BalanceResult:
    """Résultat d'un bilan massique global."""

    inlet_flow: float
    outlet_flow: float
    difference: float
    relative_error: float
    closed: bool

    def to_dict(self) -> dict:
        return {
            "inlet_flow_kg_h": self.inlet_flow,
            "outlet_flow_kg_h": self.outlet_flow,
            "difference_kg_h": self.difference,
            "relative_error": self.relative_error,
            "closed": self.closed,
        }


@dataclass
class ComponentBalanceResult:
    """Résultats des bilans massiques par constituant."""

    balances: dict[str, BalanceResult]

    @property
    def closed(self) -> bool:
        return all(result.closed for result in self.balances.values())

    def to_dict(self) -> dict:
        return {
            component: result.to_dict()
            for component, result in self.balances.items()
        }


@dataclass
class EvaporatorEffectResult:
    """Résultat du bilan massique d'un effet."""

    effect_number: int
    inlet_stream: MaterialStream
    outlet_stream: MaterialStream
    vapor_flow: float
    balance: BalanceResult
    component_balance: ComponentBalanceResult

    def to_dict(self) -> dict:
        return {
            "effect_number": self.effect_number,
            "inlet": self.inlet_stream.to_dict(),
            "outlet": self.outlet_stream.to_dict(),
            "vapor_flow_kg_h": self.vapor_flow,
            "balance": self.balance.to_dict(),
            "component_balance": self.component_balance.to_dict(),
        }


@dataclass
class EvaporationBatteryResult:
    """Résultat d'une batterie d'évaporation."""

    inlet_stream: MaterialStream
    outlet_stream: MaterialStream
    effects: list[EvaporatorEffectResult]
    total_vapor_flow: float
    balance: BalanceResult
    component_balance: ComponentBalanceResult

    @property
    def number_of_effects(self) -> int:
        return len(self.effects)

    def to_dict(self) -> dict:
        return {
            "number_of_effects": self.number_of_effects,
            "inlet": self.inlet_stream.to_dict(),
            "outlet": self.outlet_stream.to_dict(),
            "total_vapor_flow_kg_h": self.total_vapor_flow,
            "balance": self.balance.to_dict(),
            "component_balance": self.component_balance.to_dict(),
            "effects": [
                effect.to_dict()
                for effect in self.effects
            ],
        }


@dataclass
class CrystallizerResult:
    """Résultat du bilan massique du cristalliseur."""

    inlet_stream: MaterialStream
    crystal_stream: MaterialStream
    mother_liquor_stream: MaterialStream
    vapor_flow: float
    seed_crystal_flow: float
    crystallized_sucrose: float
    sucrose_recovery: float
    crystal_mass_fraction: float
    balance: BalanceResult
    component_balance: ComponentBalanceResult

    def to_dict(self) -> dict:
        return {
            "inlet": self.inlet_stream.to_dict(),
            "crystals": self.crystal_stream.to_dict(),
            "mother_liquor": self.mother_liquor_stream.to_dict(),
            "vapor_flow_kg_h": self.vapor_flow,
            "seed_crystal_flow_kg_h": self.seed_crystal_flow,
            "crystallized_sucrose_kg_h": self.crystallized_sucrose,
            "sucrose_recovery": self.sucrose_recovery,
            "crystal_mass_fraction": self.crystal_mass_fraction,
            "balance": self.balance.to_dict(),
            "component_balance": self.component_balance.to_dict(),
        }


@dataclass
class ProcessBalanceResult:
    """Résultat du bilan massique global du procédé."""

    feed_stream: MaterialStream
    evaporation_result: EvaporationBatteryResult
    crystallization_result: CrystallizerResult
    overall_balance: BalanceResult
    component_balance: ComponentBalanceResult

    def to_dict(self) -> dict:
        return {
            "feed": self.feed_stream.to_dict(),
            "evaporation": self.evaporation_result.to_dict(),
            "crystallization": self.crystallization_result.to_dict(),
            "overall_balance": self.overall_balance.to_dict(),
            "component_balance": self.component_balance.to_dict(),
        }


# ============================================================
# 6. CRÉATION DU FLUX D'ALIMENTATION
# ============================================================

def stream_from_feed_config(config) -> MaterialStream:
    """
    Convertit FeedConfig en MaterialStream.

    Les attributs attendus sont :

    mass_flow
    temperature
    pressure
    water_fraction
    sucrose_fraction
    reducing_sugars_fraction
    soluble_non_sugars_fraction
    insoluble_solids_fraction

    Les noms peuvent être adaptés à la structure de config.py.
    """

    mass_flow = _read_config(config, "mass_flow")
    temperature = _read_config(config, "temperature")
    pressure = _read_config(config, "pressure")

    composition = {
        "water": _read_config(config, "water_fraction", 0.0),
        "sucrose": _read_config(config, "sucrose_fraction", 0.0),
        "reducing_sugars": _read_config(
            config, "reducing_sugars_fraction",
            _read_config(config, "reducing_sugars", 0.0),
        ),
        "soluble_non_sugars": _read_config(
            config, "soluble_non_sugars_fraction",
            _read_config(config, "soluble_non_sugars", 0.0),
        ),
        "insoluble_solids": _read_config(
            config, "insoluble_solids_fraction",
            _read_config(config, "insoluble_solids", 0.0),
        ),
    }

    return MaterialStream(
        name="Industrial feed",
        mass_flow=mass_flow,
        composition=composition,
        temperature=temperature,
        pressure=pressure,
    )


# ============================================================
# 7. BILANS MASSIQUES
# ============================================================

def calculate_balance(
    inlet_flow: float,
    outlet_flow: float,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> BalanceResult:
    """Calcule et vérifie un bilan massique global."""

    inlet_flow = validate_nonnegative(inlet_flow, "Entrées")
    outlet_flow = validate_nonnegative(outlet_flow, "Sorties")
    tolerance = validate_tolerance(tolerance)

    difference = inlet_flow - outlet_flow

    relative_error = safe_relative_error(
        difference,
        inlet_flow,
    )

    closed = relative_error <= tolerance

    return BalanceResult(
        inlet_flow=inlet_flow,
        outlet_flow=outlet_flow,
        difference=difference,
        relative_error=relative_error,
        closed=closed,
    )


def calculate_component_balances(
    inlet_streams: list[MaterialStream],
    outlet_streams: list[MaterialStream],
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> ComponentBalanceResult:
    """Calcule les bilans de chaque constituant."""

    tolerance = validate_tolerance(tolerance)

    inlet_flows = {component: 0.0 for component in COMPONENTS}
    outlet_flows = {component: 0.0 for component in COMPONENTS}

    for stream in inlet_streams:

        for component, flow in stream.component_flows.items():
            inlet_flows[component] += flow

    for stream in outlet_streams:

        for component, flow in stream.component_flows.items():
            outlet_flows[component] += flow

    results = {}

    for component in COMPONENTS:

        results[component] = calculate_balance(
            inlet_flows[component],
            outlet_flows[component],
            tolerance,
        )

    return ComponentBalanceResult(balances=results)


def assert_balance_closed(
    result: BalanceResult,
    description: str = "Bilan massique",
):
    """Déclenche une exception si le bilan n'est pas fermé."""

    if not result.closed:
        raise BalanceClosureError(
            f"{description} non fermé. "
            f"Écart = {result.difference:.8f} kg/h ; "
            f"erreur relative = {result.relative_error:.3e}."
        )


def assert_component_balances_closed(
    result: ComponentBalanceResult,
    description: str = "Bilan par constituant",
):
    """Vérifie la fermeture de tous les constituants."""

    for component, balance in result.balances.items():

        assert_balance_closed(
            balance,
            f"{description} - {component}",
        )


# ============================================================
# 8. CALCUL DE L'ÉVAPORATION NÉCESSAIRE
# ============================================================

def calculate_required_evaporation(
    inlet_stream: MaterialStream,
    target_concentration: float,
) -> dict:
    """
    Calcule l'évaporation théorique nécessaire pour atteindre
    une concentration cible en solides solubles.

    Hypothèses :
    - Seule l'eau est évaporée.
    - Les solides solubles sont conservés.
    - Les matières insolubles sont conservées.
    - Aucun entraînement de gouttelettes.
    - Aucun apport de matière.

    La concentration cible est définie par :

        solides solubles / débit total final

    Cette fonction ne réalise pas le dimensionnement thermique.
    """

    target_concentration = validate_fraction(
        target_concentration,
        "Concentration cible",
    )

    if target_concentration <= 0:
        raise CompositionError(
            "La concentration cible doit être strictement positive."
        )

    inlet_soluble_fraction = inlet_stream.soluble_solids_fraction

    if target_concentration < inlet_soluble_fraction - DEFAULT_TOLERANCE:
        raise MassBalanceError(
            "La concentration cible est inférieure à la "
            "concentration initiale. Une évaporation ne peut "
            "pas diluer le produit."
        )

    soluble_flow = inlet_stream.soluble_solids_flow
    nonvolatile_flow = inlet_stream.total_solids_flow

    final_flow = soluble_flow / target_concentration

    if final_flow < nonvolatile_flow - DEFAULT_TOLERANCE:
        raise MassBalanceError(
            "La concentration cible conduirait à un débit final "
            "inférieur à la masse des constituants non volatils."
        )

    final_flow = max(final_flow, nonvolatile_flow)

    water_evaporated = inlet_stream.mass_flow - final_flow

    if water_evaporated < -DEFAULT_TOLERANCE:
        raise MassBalanceError(
            "Le calcul nécessite un ajout d'eau au lieu "
            "d'une évaporation."
        )

    water_evaporated = max(0.0, water_evaporated)

    available_water = inlet_stream.water_flow

    if water_evaporated > available_water + DEFAULT_TOLERANCE:
        raise MassBalanceError(
            "La quantité d'eau à évaporer dépasse l'eau disponible."
        )

    return {
        "initial_flow_kg_h": inlet_stream.mass_flow,
        "initial_soluble_solids_fraction": inlet_soluble_fraction,
        "target_concentration": target_concentration,
        "final_flow_kg_h": final_flow,
        "water_evaporated_kg_h": water_evaporated,
        "available_water_kg_h": available_water,
        "remaining_water_kg_h": available_water - water_evaporated,
        "evaporation_fraction": (
            water_evaporated / inlet_stream.mass_flow
            if inlet_stream.mass_flow > 0 else 0.0
        ),
    }


# ============================================================
# 9. BILAN D'UN EFFET D'ÉVAPORATION
# ============================================================

def calculate_evaporator_effect(
    inlet_stream: MaterialStream,
    vapor_flow: float,
    effect_number: int = 1,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> EvaporatorEffectResult:
    """
    Réalise le bilan massique d'un effet d'évaporation.

    Seule l'eau est évaporée.

    Les constituants non volatils sont conservés.
    """

    if isinstance(effect_number, bool) or not isinstance(
        effect_number, int
    ) or effect_number < 1:
        raise ConfigurationError(
            "Le numéro de l'effet doit être un entier positif."
        )

    vapor_flow = validate_nonnegative(
        vapor_flow,
        "Débit de vapeur évaporée",
    )

    tolerance = validate_tolerance(tolerance)

    if vapor_flow > inlet_stream.water_flow + tolerance:
        raise FlowRateError(
            "Le débit de vapeur dépasse le débit d'eau disponible."
        )

    actual_vapor = min(vapor_flow, inlet_stream.water_flow)

    outlet_flow = inlet_stream.mass_flow - actual_vapor

    component_flows = dict(inlet_stream.component_flows)

    component_flows["water"] -= actual_vapor

    if component_flows["water"] < -tolerance:
        raise FlowRateError(
            "Le débit d'eau sortant est négatif."
        )

    component_flows["water"] = max(
        0.0,
        component_flows["water"],
    )

    if outlet_flow <= NUMERICAL_EPSILON:
        raise FlowRateError(
            "Le débit sortant de l'effet est nul."
        )

    outlet_composition = {
        component: component_flows[component] / outlet_flow
        for component in COMPONENTS
    }

    outlet_stream = MaterialStream(
        name=f"Effect {effect_number} outlet",
        mass_flow=outlet_flow,
        composition=outlet_composition,
        temperature=inlet_stream.temperature,
        pressure=inlet_stream.pressure,
    )

    vapor_stream = MaterialStream(
        name=f"Effect {effect_number} vapor",
        mass_flow=actual_vapor,
        composition={
            "water": 1.0,
            "sucrose": 0.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        },
        temperature=inlet_stream.temperature,
        pressure=inlet_stream.pressure,
    )

    balance = calculate_balance(
        inlet_stream.mass_flow,
        outlet_stream.mass_flow + vapor_stream.mass_flow,
        tolerance,
    )

    component_balance = calculate_component_balances(
        [inlet_stream],
        [outlet_stream, vapor_stream],
        tolerance,
    )

    return EvaporatorEffectResult(
        effect_number=effect_number,
        inlet_stream=inlet_stream,
        outlet_stream=outlet_stream,
        vapor_flow=actual_vapor,
        balance=balance,
        component_balance=component_balance,
    )


# ============================================================
# 10. RÉPARTITION DE L'ÉVAPORATION
# ============================================================

def distribute_evaporation(
    total_evaporation: float,
    number_of_effects: int,
    weights: Optional[list[float]] = None,
) -> list[float]:
    """
    Répartit un débit total d'évaporation entre les effets.

    Les poids permettent de définir une répartition imposée.

    Attention :
    Cette fonction ne calcule pas la répartition physique
    thermodynamique. Elle réalise uniquement une allocation
    massique selon les poids fournis.
    """

    total_evaporation = validate_nonnegative(
        total_evaporation,
        "Évaporation totale",
    )

    if isinstance(number_of_effects, bool) or not isinstance(
        number_of_effects, int
    ) or number_of_effects < 1:
        raise ConfigurationError(
            "Le nombre d'effets doit être un entier positif."
        )

    if weights is None:
        weights = [1.0] * number_of_effects

    if not isinstance(weights, (list, tuple)):
        raise ConfigurationError(
            "Les poids doivent être une liste ou un tuple."
        )

    if len(weights) != number_of_effects:
        raise ConfigurationError(
            "Le nombre de poids doit être égal au nombre d'effets."
        )

    validated_weights = [
        validate_positive(weight, f"Poids effet {index + 1}")
        for index, weight in enumerate(weights)
    ]

    weight_sum = sum(validated_weights)

    evaporation = [
        total_evaporation * weight / weight_sum
        for weight in validated_weights
    ]

    # Correction du résidu d'arrondi sur le dernier effet.
    evaporation[-1] = total_evaporation - sum(evaporation[:-1])

    return evaporation


# ============================================================
# 11. BATTERIE D'ÉVAPORATION
# ============================================================

def calculate_evaporation_battery(
    inlet_stream: MaterialStream,
    total_evaporation: float,
    number_of_effects: int,
    weights: Optional[list[float]] = None,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> EvaporationBatteryResult:
    """
    Réalise les bilans massiques successifs d'une batterie.

    Le nombre d'effets est configurable.

    Hypothèse :
    Les effets sont parcourus dans le sens de passage du jus.

    Les effets ne sont pas encore thermiquement couplés ici.
    """

    total_evaporation = validate_nonnegative(
        total_evaporation,
        "Évaporation totale",
    )

    if total_evaporation > inlet_stream.water_flow + tolerance:
        raise FlowRateError(
            "L'évaporation totale dépasse l'eau disponible."
        )

    evaporation_distribution = distribute_evaporation(
        total_evaporation,
        number_of_effects,
        weights,
    )

    current_stream = inlet_stream
    effect_results = []

    for index, vapor_flow in enumerate(
        evaporation_distribution,
        start=1,
    ):

        result = calculate_evaporator_effect(
            inlet_stream=current_stream,
            vapor_flow=vapor_flow,
            effect_number=index,
            tolerance=tolerance,
        )

        effect_results.append(result)
        current_stream = result.outlet_stream

    total_vapor = sum(
        effect.vapor_flow
        for effect in effect_results
    )

    overall_balance = calculate_balance(
        inlet_stream.mass_flow,
        current_stream.mass_flow + total_vapor,
        tolerance,
    )

    component_balance = calculate_component_balances(
        [inlet_stream],
        [
            current_stream,
            *[
                MaterialStream(
                    name=f"Effect {effect.effect_number} vapor",
                    mass_flow=effect.vapor_flow,
                    composition={
                        "water": 1.0,
                        "sucrose": 0.0,
                        "reducing_sugars": 0.0,
                        "soluble_non_sugars": 0.0,
                        "insoluble_solids": 0.0,
                    },
                    temperature=effect.inlet_stream.temperature,
                    pressure=effect.inlet_stream.pressure,
                )
                for effect in effect_results
            ],
        ],
        tolerance,
    )

    assert_balance_closed(
        overall_balance,
        "Bilan global de la batterie",
    )

    assert_component_balances_closed(
        component_balance,
        "Bilan de la batterie par constituant",
    )

    return EvaporationBatteryResult(
        inlet_stream=inlet_stream,
        outlet_stream=current_stream,
        effects=effect_results,
        total_vapor_flow=total_vapor,
        balance=overall_balance,
        component_balance=component_balance,
    )


# ============================================================
# 12. BILAN MASSIQUE DU CRISTALLISEUR
# ============================================================

def calculate_crystallizer_balance(
    inlet_stream: MaterialStream,
    sucrose_recovery: float,
    vapor_flow: float = 0.0,
    seed_crystal_flow: float = 0.0,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> CrystallizerResult:
    """
    Réalise un bilan massique simplifié du cristalliseur.

    Hypothèses :
    - Une fraction du saccharose entrant cristallise.
    - Les sucres réducteurs et non-sucres restent dans
      la liqueur mère.
    - L'eau peut être évaporée sous vide.
    - Les semences constituent un apport externe de saccharose.
    - Les semences sont intégralement récupérées dans les cristaux.

    Le rendement de récupération est calculé par rapport
    au saccharose de la liqueur entrante, hors semences.

    Ce modèle ne résout pas l'équilibre de solubilité ni
    la cinétique de cristallisation.
    """

    sucrose_recovery = validate_fraction(
        sucrose_recovery,
        "Rendement de récupération du saccharose",
    )

    vapor_flow = validate_nonnegative(
        vapor_flow,
        "Débit de vapeur du cristalliseur",
    )

    seed_crystal_flow = validate_nonnegative(
        seed_crystal_flow,
        "Débit des semences",
    )

    tolerance = validate_tolerance(tolerance)

    if vapor_flow > inlet_stream.water_flow + tolerance:
        raise FlowRateError(
            "L'évaporation dépasse l'eau disponible dans "
            "le cristalliseur."
        )

    actual_vapor = min(vapor_flow, inlet_stream.water_flow)

    sucrose_feed = inlet_stream.sucrose_flow

    crystallized_sucrose = sucrose_feed * sucrose_recovery

    remaining_sucrose = sucrose_feed - crystallized_sucrose

    total_crystal_flow = (
        crystallized_sucrose + seed_crystal_flow
    )

    remaining_water = inlet_stream.water_flow - actual_vapor

    mother_component_flows = {
        "water": remaining_water,
        "sucrose": remaining_sucrose,
        "reducing_sugars": inlet_stream.reducing_sugars_flow,
        "soluble_non_sugars": inlet_stream.soluble_non_sugars_flow,
        "insoluble_solids": inlet_stream.insoluble_solids_flow,
    }

    mother_flow = sum(mother_component_flows.values())

    if total_crystal_flow <= NUMERICAL_EPSILON:
        crystal_composition = {
            "water": 0.0,
            "sucrose": 1.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        }
        crystal_stream = MaterialStream(
            name="Saccharose crystals",
            mass_flow=0.0,
            composition=crystal_composition,
            temperature=inlet_stream.temperature,
            pressure=inlet_stream.pressure,
        )
    else:
        crystal_stream = MaterialStream(
            name="Saccharose crystals",
            mass_flow=total_crystal_flow,
            composition={
                "water": 0.0,
                "sucrose": 1.0,
                "reducing_sugars": 0.0,
                "soluble_non_sugars": 0.0,
                "insoluble_solids": 0.0,
            },
            temperature=inlet_stream.temperature,
            pressure=inlet_stream.pressure,
        )

    if mother_flow <= NUMERICAL_EPSILON:
        mother_stream = MaterialStream(
            name="Mother liquor",
            mass_flow=0.0,
            composition={
                "water": 0.0,
                "sucrose": 0.0,
                "reducing_sugars": 0.0,
                "soluble_non_sugars": 0.0,
                "insoluble_solids": 0.0,
            },
            temperature=inlet_stream.temperature,
            pressure=inlet_stream.pressure,
        )
    else:
        mother_stream = MaterialStream(
            name="Mother liquor",
            mass_flow=mother_flow,
            composition={
                component: flow / mother_flow
                for component, flow in mother_component_flows.items()
            },
            temperature=inlet_stream.temperature,
            pressure=inlet_stream.pressure,
        )

    vapor_stream = MaterialStream(
        name="Crystallizer vapor",
        mass_flow=actual_vapor,
        composition={
            "water": 1.0,
            "sucrose": 0.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        },
        temperature=inlet_stream.temperature,
        pressure=inlet_stream.pressure,
    )

    seed_stream = MaterialStream(
        name="Crystal seeds",
        mass_flow=seed_crystal_flow,
        composition={
            "water": 0.0,
            "sucrose": 1.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        },
        temperature=inlet_stream.temperature,
        pressure=inlet_stream.pressure,
    )

    balance = calculate_balance(
        inlet_stream.mass_flow + seed_crystal_flow,
        crystal_stream.mass_flow
        + mother_stream.mass_flow
        + vapor_stream.mass_flow,
        tolerance,
    )

    component_balance = calculate_component_balances(
        [inlet_stream, seed_stream],
        [crystal_stream, mother_stream, vapor_stream],
        tolerance,
    )

    assert_balance_closed(
        balance,
        "Bilan massique du cristalliseur",
    )

    assert_component_balances_closed(
        component_balance,
        "Bilan du cristalliseur par constituant",
    )

    # Fraction massique de cristaux dans les produits condensés.
    # La vapeur est exclue du dénominateur.
    condensed_products = (
        crystal_stream.mass_flow + mother_stream.mass_flow
    )

    crystal_mass_fraction = (
        crystal_stream.mass_flow / condensed_products
        if condensed_products > NUMERICAL_EPSILON
        else 0.0
    )

    return CrystallizerResult(
        inlet_stream=inlet_stream,
        crystal_stream=crystal_stream,
        mother_liquor_stream=mother_stream,
        vapor_flow=actual_vapor,
        seed_crystal_flow=seed_crystal_flow,
        crystallized_sucrose=crystallized_sucrose,
        sucrose_recovery=sucrose_recovery,
        crystal_mass_fraction=crystal_mass_fraction,
        balance=balance,
        component_balance=component_balance,
    )


# ============================================================
# 13. COMPARAISON DE DEUX FLUX
# ============================================================

def streams_are_equal(
    stream_a: MaterialStream,
    stream_b: MaterialStream,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> bool:
    """
    Vérifie que deux flux ont les mêmes débits de constituants.

    La température et la pression ne sont pas comparées :
    elles peuvent changer entre deux équipements.
    """

    tolerance = validate_tolerance(tolerance)

    if abs(stream_a.mass_flow - stream_b.mass_flow) > tolerance:
        return False

    for component in COMPONENTS:

        difference = abs(
            stream_a.component_flows[component]
            - stream_b.component_flows[component]
        )

        reference = max(
            abs(stream_a.component_flows[component]),
            abs(stream_b.component_flows[component]),
            1.0,
        )

        if difference / reference > tolerance:
            return False

    return True


# ============================================================
# 14. BILAN GLOBAL DU PROCÉDÉ
# ============================================================

def calculate_process_balance(
    feed_stream: MaterialStream,
    evaporation_result: EvaporationBatteryResult,
    crystallization_result: CrystallizerResult,
    tolerance: float = DEFAULT_CLOSURE_TOLERANCE,
) -> ProcessBalanceResult:
    """
    Vérifie la cohérence massique entre les équipements.

    Vérifications :
    1. Alimentation = entrée de la batterie.
    2. Sortie de la batterie = entrée du cristalliseur.
    3. Fermeture globale du procédé.

    Les semences sont considérées comme un apport externe.
    """

    tolerance = validate_tolerance(tolerance)

    if not streams_are_equal(
        feed_stream,
        evaporation_result.inlet_stream,
        tolerance,
    ):
        raise MassBalanceError(
            "Incohérence entre l'alimentation du procédé "
            "et l'entrée de la batterie d'évaporation."
        )

    if not streams_are_equal(
        evaporation_result.outlet_stream,
        crystallization_result.inlet_stream,
        tolerance,
    ):
        raise MassBalanceError(
            "Incohérence entre la sortie de la batterie "
            "et l'entrée du cristalliseur."
        )

    evaporation_vapor = evaporation_result.total_vapor_flow

    crystallization_vapor = crystallization_result.vapor_flow

    external_seeds = crystallization_result.seed_crystal_flow

    final_crystals = (
        crystallization_result.crystal_stream.mass_flow
    )

    final_mother_liquor = (
        crystallization_result.mother_liquor_stream.mass_flow
    )

    overall_balance = calculate_balance(
        feed_stream.mass_flow + external_seeds,
        evaporation_vapor
        + crystallization_vapor
        + final_crystals
        + final_mother_liquor,
        tolerance,
    )

    all_vapor = [
        MaterialStream(
            name=f"Evaporation vapor {index + 1}",
            mass_flow=effect.vapor_flow,
            composition={
                "water": 1.0,
                "sucrose": 0.0,
                "reducing_sugars": 0.0,
                "soluble_non_sugars": 0.0,
                "insoluble_solids": 0.0,
            },
        )
        for index, effect in enumerate(
            evaporation_result.effects
        )
    ]

    crystallizer_vapor_stream = MaterialStream(
        name="Crystallizer vapor",
        mass_flow=crystallization_vapor,
        composition={
            "water": 1.0,
            "sucrose": 0.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        },
    )

    seed_stream = MaterialStream(
        name="External crystal seeds",
        mass_flow=external_seeds,
        composition={
            "water": 0.0,
            "sucrose": 1.0,
            "reducing_sugars": 0.0,
            "soluble_non_sugars": 0.0,
            "insoluble_solids": 0.0,
        },
    )

    component_balance = calculate_component_balances(
        [feed_stream, seed_stream],
        [
            crystallization_result.crystal_stream,
            crystallization_result.mother_liquor_stream,
            *all_vapor,
            crystallizer_vapor_stream,
        ],
        tolerance,
    )

    assert_balance_closed(
        overall_balance,
        "Bilan global du procédé",
    )

    assert_component_balances_closed(
        component_balance,
        "Bilan global par constituant",
    )

    return ProcessBalanceResult(
        feed_stream=feed_stream,
        evaporation_result=evaporation_result,
        crystallization_result=crystallization_result,
        overall_balance=overall_balance,
        component_balance=component_balance,
    )


# ============================================================
# 15. RAPPORTS
# ============================================================

def print_stream_report(stream: MaterialStream):
    """Affiche les caractéristiques d'un flux."""

    print("\n" + "=" * 65)
    print(f"FLUX : {stream.name}")
    print("=" * 65)

    print(f"Débit total              : {stream.mass_flow:,.3f} kg/h")
    print(f"Débit d'eau              : {stream.water_flow:,.3f} kg/h")
    print(f"Débit de saccharose      : {stream.sucrose_flow:,.3f} kg/h")
    print(
        f"Débit de sucres réducteurs : "
        f"{stream.reducing_sugars_flow:,.3f} kg/h"
    )
    print(
        f"Débit de non-sucres      : "
        f"{stream.soluble_non_sugars_flow:,.3f} kg/h"
    )
    print(
        f"Débit de matières insolubles : "
        f"{stream.insoluble_solids_flow:,.3f} kg/h"
    )

    print(
        f"Matière sèche            : "
        f"{stream.dry_matter_fraction * 100:.3f} %"
    )
    print(
        f"Solides solubles         : "
        f"{stream.soluble_solids_fraction * 100:.3f} %"
    )
    print(
        f"Pureté saccharosique     : "
        f"{stream.sucrose_purity * 100:.3f} %"
    )

    if stream.temperature is not None:
        print(f"Température              : {stream.temperature:.3f} °C")

    if stream.pressure is not None:
        print(f"Pression absolue         : {stream.pressure:.5f} MPa")


def print_balance_report(
    result: BalanceResult,
    title: str = "BILAN MASSIQUE",
):
    """Affiche les résultats d'un bilan."""

    print("\n" + "-" * 65)
    print(title)
    print("-" * 65)

    print(f"Entrées        : {result.inlet_flow:,.6f} kg/h")
    print(f"Sorties        : {result.outlet_flow:,.6f} kg/h")
    print(f"Écart          : {result.difference:,.10f} kg/h")
    print(f"Erreur relative: {result.relative_error:.3e}")
    print(f"Fermeture      : {'OUI' if result.closed else 'NON'}")


def print_component_balance_report(
    result: ComponentBalanceResult,
):
    """Affiche les bilans par constituant."""

    print("\n" + "=" * 65)
    print("BILANS MASSIQUES PAR CONSTITUANT")
    print("=" * 65)

    for component, balance in result.balances.items():

        status = "FERMÉ" if balance.closed else "NON FERMÉ"

        print(
            f"{component:25s} | "
            f"Écart : {balance.difference:12.6f} kg/h | "
            f"{status}"
        )


def print_evaporation_report(
    result: EvaporationBatteryResult,
):
    """Affiche le rapport de la batterie d'évaporation."""

    print("\n" + "#" * 70)
    print("RAPPORT DE LA BATTERIE D'ÉVAPORATION")
    print("#" * 70)

    print(f"Nombre d'effets : {result.number_of_effects}")

    print_stream_report(result.inlet_stream)
    print_stream_report(result.outlet_stream)

    print("\nDÉTAIL DES EFFETS")

    for effect in result.effects:

        print(
            f"\nEffet {effect.effect_number} : "
            f"Vapeur produite = "
            f"{effect.vapor_flow:,.3f} kg/h"
        )

        print(
            f"  Débit entrant : "
            f"{effect.inlet_stream.mass_flow:,.3f} kg/h"
        )

        print(
            f"  Débit sortant : "
            f"{effect.outlet_stream.mass_flow:,.3f} kg/h"
        )

        print(
            f"  Solides solubles : "
            f"{effect.outlet_stream.soluble_solids_fraction * 100:.3f} %"
        )

    print(
        f"\nÉvaporation totale : "
        f"{result.total_vapor_flow:,.3f} kg/h"
    )

    print_balance_report(
        result.balance,
        "FERMETURE DE LA BATTERIE",
    )

    print_component_balance_report(result.component_balance)


def print_crystallizer_report(result: CrystallizerResult):
    """Affiche le rapport du cristalliseur."""

    print("\n" + "#" * 70)
    print("RAPPORT DU CRISTALLISEUR")
    print("#" * 70)

    print_stream_report(result.inlet_stream)
    print_stream_report(result.crystal_stream)
    print_stream_report(result.mother_liquor_stream)

    print(
        f"\nSaccharose cristallisé : "
        f"{result.crystallized_sucrose:,.3f} kg/h"
    )

    print(
        f"Récupération du saccharose : "
        f"{result.sucrose_recovery * 100:.3f} %"
    )

    print(
        f"Fraction massique des cristaux dans les produits condensés : "
        f"{result.crystal_mass_fraction * 100:.3f} %"
    )

    print(
        f"Vapeur du cristalliseur : "
        f"{result.vapor_flow:,.3f} kg/h"
    )

    print(
        f"Semences introduites : "
        f"{result.seed_crystal_flow:,.3f} kg/h"
    )

    print_balance_report(
        result.balance,
        "FERMETURE DU CRISTALLISEUR",
    )

    print_component_balance_report(result.component_balance)


# ============================================================
# 16. DÉMONSTRATION
# ============================================================

def run_mass_balance_demo():
    """
    Démonstration indépendante du module.

    Les données sont illustratives.
    Elles ne représentent pas des données industrielles validées.

    Exécution :
        python -m models.mass_balance
    """

    print("\n" + "=" * 70)
    print("SUGAR PROCESS SIMULATOR")
    print("DÉMONSTRATION DES BILANS MASSIQUES")
    print("=" * 70)

    # --------------------------------------------------------
    # 1. Alimentation illustrative
    # --------------------------------------------------------

    feed = MaterialStream(
        name="Industrial sweet liquor",
        mass_flow=10000.0,
        composition={
            "water": 0.30,
            "sucrose": 0.60,
            "reducing_sugars": 0.02,
            "soluble_non_sugars": 0.08,
            "insoluble_solids": 0.0,
        },
        temperature=80.0,
        pressure=0.20,
    )

    print_stream_report(feed)

    # --------------------------------------------------------
    # 2. Concentration cible
    # --------------------------------------------------------

    target_concentration = 0.80

    evaporation = calculate_required_evaporation(
        feed,
        target_concentration,
    )

    print("\nCALCUL DE L'ÉVAPORATION NÉCESSAIRE")

    for key, value in evaporation.items():
        print(f"{key:40s}: {value}")

    # --------------------------------------------------------
    # 3. Batterie multi-effets
    # --------------------------------------------------------

    number_of_effects = 4

    battery = calculate_evaporation_battery(
        inlet_stream=feed,
        total_evaporation=evaporation["water_evaporated_kg_h"],
        number_of_effects=number_of_effects,
    )

    print_evaporation_report(battery)

    # --------------------------------------------------------
    # 4. Cristallisation simplifiée
    # --------------------------------------------------------

    crystallizer = calculate_crystallizer_balance(
        inlet_stream=battery.outlet_stream,
        sucrose_recovery=0.70,
        vapor_flow=0.0,
        seed_crystal_flow=10.0,
    )

    print_crystallizer_report(crystallizer)

    # --------------------------------------------------------
    # 5. Bilan global
    # --------------------------------------------------------

    process = calculate_process_balance(
        feed_stream=feed,
        evaporation_result=battery,
        crystallization_result=crystallizer,
    )

    print_balance_report(
        process.overall_balance,
        "BILAN MASSIQUE GLOBAL DU PROCÉDÉ",
    )

    print_component_balance_report(
        process.component_balance
    )

    print("\n" + "=" * 70)
    print("DÉMONSTRATION TERMINÉE")
    print("=" * 70)


# ============================================================
# 17. POINT D'ENTRÉE
# ============================================================

if __name__ == "__main__":
    run_mass_balance_demo()
