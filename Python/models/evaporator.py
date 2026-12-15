
"""
models/evaporator.py
============================================================

Batterie d'evaporation multi-effets pour SUGAR PROCESS SIMULATOR.

PROCEDE
-------
Concentration d'une liqueur sucrée industrielle par evaporation
de l'eau dans une batterie multi-effets.

Configuration initiale :
    - Alimentation directe (forward feed).
    - Nombre d'effets configurable.
    - Pressions absolues decroissantes.
    - Evaporation repartie suivant des poids definis.
    - Calcul de la concentration apres chaque effet.
    - Prise en compte facultative de la BPE.
    - Estimation des charges thermiques.

UNITES
------
Debit massique       : kg/h
Temperature          : degC
Pression             : MPa absolus
Enthalpie            : kJ/kg
Puissance thermique  : kW
Surface              : m2
Concentration        : fraction massique

IMPORTANT
---------
Ce module comporte deux niveaux :

1. Modele massique :
   bilan exact sous les hypotheses indiquees.

2. Estimation thermique :
   estimation de la chaleur necessaire a l'evaporation.

Ce n'est PAS encore un solveur thermique rigoureux de batterie
multi-effets. Le calcul de la consommation reelle de vapeur
necessitera un modele couple des effets, des echanges thermiques,
des pertes et des conditions de fonctionnement.

Python : 3.11+
"""

from __future__ import annotations

import math

from dataclasses import dataclass, field
from typing import Optional, Sequence


# ============================================================
# 1. EXCEPTIONS
# ============================================================

class EvaporatorError(Exception):
    """Erreur generale du modele d'evaporation."""


class EvaporatorInputError(EvaporatorError):
    """Erreur dans les donnees d'entree."""


class EvaporatorBalanceError(EvaporatorError):
    """Erreur de fermeture du bilan massique."""


class EvaporatorThermalError(EvaporatorError):
    """Erreur dans le calcul thermique."""


class EvaporatorConfigurationError(EvaporatorError):
    """Configuration physique invalide."""


# ============================================================
# 2. CONSTANTES
# ============================================================

DEFAULT_TOLERANCE = 1e-8

COMPONENTS = (
    "water",
    "sucrose",
    "reducing_sugars",
    "soluble_non_sugars",
    "insoluble_solids",
)


# ============================================================
# 3. OUTILS DE VALIDATION
# ============================================================

def _finite_number(value, name: str) -> float:
    """Convertit une valeur en nombre fini."""

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise EvaporatorInputError(
            f"{name} doit etre numerique."
        ) from exc

    if not math.isfinite(result):
        raise EvaporatorInputError(
            f"{name} doit etre une valeur finie."
        )

    return result


def _nonnegative(value, name: str) -> float:
    result = _finite_number(value, name)

    if result < 0:
        raise EvaporatorInputError(
            f"{name} ne peut pas etre negatif."
        )

    return result


def _positive(value, name: str) -> float:
    result = _finite_number(value, name)

    if result <= 0:
        raise EvaporatorInputError(
            f"{name} doit etre strictement positif."
        )

    return result


def _validate_fraction(value, name: str) -> float:
    result = _finite_number(value, name)

    if not 0 < result <= 1:
        raise EvaporatorInputError(
            f"{name} doit etre compris entre 0 et 1."
        )

    return result


def _validate_integer(value, name: str) -> int:
    if isinstance(value, bool):
        raise EvaporatorInputError(
            f"{name} doit etre un entier."
        )

    try:
        integer = int(value)
    except (TypeError, ValueError) as exc:
        raise EvaporatorInputError(
            f"{name} doit etre un entier."
        ) from exc

    if integer != value or integer <= 0:
        raise EvaporatorInputError(
            f"{name} doit etre un entier strictement positif."
        )

    return integer


# ============================================================
# 4. FLUX MASSIQUE
# ============================================================

@dataclass
class EvaporatorStream:
    """
    Flux massique de liqueur.

    Tous les constituants sont exprimes en kg/h.
    """

    water: float
    sucrose: float
    reducing_sugars: float = 0.0
    soluble_non_sugars: float = 0.0
    insoluble_solids: float = 0.0

    def __post_init__(self):

        for component in COMPONENTS:
            value = _nonnegative(
                getattr(self, component),
                component,
            )
            setattr(self, component, value)

        if self.total_flow <= 0:
            raise EvaporatorInputError(
                "Le debit total du flux doit etre positif."
            )

    @property
    def total_flow(self) -> float:
        return sum(
            getattr(self, component)
            for component in COMPONENTS
        )

    @property
    def soluble_solids(self) -> float:
        return (
            self.sucrose
            + self.reducing_sugars
            + self.soluble_non_sugars
        )

    @property
    def dry_solids(self) -> float:
        return self.soluble_solids + self.insoluble_solids

    @property
    def liquid_solution_flow(self) -> float:
        """
        Masse de la phase liquide hors solides insolubles.
        """

        return self.water + self.soluble_solids

    @property
    def soluble_solids_fraction(self) -> float:
        """
        Fraction massique de matiere seche soluble.

        Convention :
            Brix simplifie = solides solubles /
                             (eau + solides solubles)

        Les insolubles sont exclus du denominateur.
        """

        denominator = self.liquid_solution_flow

        if denominator <= 0:
            return 0.0

        return self.soluble_solids / denominator

    @property
    def water_fraction(self) -> float:
        denominator = self.liquid_solution_flow

        if denominator <= 0:
            return 0.0

        return self.water / denominator

    def to_dict(self) -> dict:
        return {
            component: getattr(self, component)
            for component in COMPONENTS
        } | {
            "total_flow": self.total_flow,
            "soluble_solids": self.soluble_solids,
            "dry_solids": self.dry_solids,
            "soluble_solids_fraction": (
                self.soluble_solids_fraction
            ),
        }


# ============================================================
# 5. CONFIGURATION DE LA BATTERIE
# ============================================================

@dataclass
class EvaporatorConfig:
    """
    Configuration generale de la batterie d'evaporation.

    Parametres principaux
    ---------------------
    number_of_effects:
        Nombre d'effets.

    steam_pressure_MPa_abs:
        Pression absolue de la vapeur chauffante.

    last_effect_pressure_MPa_abs:
        Pression absolue dans le dernier effet.

    target_soluble_solids_fraction:
        Concentration cible en matiere seche soluble.

    effect_pressures_MPa_abs:
        Pressions individuelles facultatives.

    evaporation_weights:
        Poids de repartition de l'eau evaporee.
        Si None, repartition uniforme.

    bpe_C:
        Elevation du point d'ebullition.
        Peut etre un scalaire commun ou une valeur par effet.

    overall_heat_transfer_coefficient_W_m2_K:
        Coefficient global U facultatif.

    lmtd_K:
        Difference moyenne logarithmique de temperature
        facultative pour le dimensionnement.
    """

    number_of_effects: int = 4

    feed_configuration: str = "forward_feed"

    steam_pressure_MPa_abs: float = 0.35

    last_effect_pressure_MPa_abs: float = 0.020

    target_soluble_solids_fraction: float = 0.80

    effect_pressures_MPa_abs: Optional[
        Sequence[float]
    ] = None

    evaporation_weights: Optional[
        Sequence[float]
    ] = None

    bpe_C: float | Sequence[float] = 0.0

    overall_heat_transfer_coefficient_W_m2_K: Optional[
        float
    ] = None

    lmtd_K: Optional[float] = None

    tolerance: float = DEFAULT_TOLERANCE

    def __post_init__(self):

        self.number_of_effects = _validate_integer(
            self.number_of_effects,
            "number_of_effects",
        )

        self.steam_pressure_MPa_abs = _positive(
            self.steam_pressure_MPa_abs,
            "steam_pressure_MPa_abs",
        )

        self.last_effect_pressure_MPa_abs = _positive(
            self.last_effect_pressure_MPa_abs,
            "last_effect_pressure_MPa_abs",
        )

        self.target_soluble_solids_fraction = (
            _validate_fraction(
                self.target_soluble_solids_fraction,
                "target_soluble_solids_fraction",
            )
        )

        self.tolerance = _positive(
            self.tolerance,
            "tolerance",
        )

        if self.feed_configuration != "forward_feed":
            raise EvaporatorConfigurationError(
                "Cette version prend uniquement en charge "
                "l'alimentation directe forward_feed."
            )

        if (
            self.steam_pressure_MPa_abs
            <= self.last_effect_pressure_MPa_abs
        ):
            raise EvaporatorConfigurationError(
                "La pression de vapeur chauffante doit etre "
                "superieure a celle du dernier effet."
            )

        self._validate_pressures()
        self._validate_weights()
        self._validate_bpe()

        if (
            self.overall_heat_transfer_coefficient_W_m2_K
            is not None
        ):
            self.overall_heat_transfer_coefficient_W_m2_K = (
                _positive(
                    self.overall_heat_transfer_coefficient_W_m2_K,
                    "overall_heat_transfer_coefficient_W_m2_K",
                )
            )

        if self.lmtd_K is not None:
            self.lmtd_K = _positive(
                self.lmtd_K,
                "lmtd_K",
            )

    def _validate_pressures(self):

        if self.effect_pressures_MPa_abs is None:
            return

        pressures = [
            _positive(p, "effect_pressure")
            for p in self.effect_pressures_MPa_abs
        ]

        if len(pressures) != self.number_of_effects:
            raise EvaporatorConfigurationError(
                "Le nombre de pressions doit correspondre "
                "au nombre d'effets."
            )

        if any(
            pressures[i] <= pressures[i + 1]
            for i in range(len(pressures) - 1)
        ):
            raise EvaporatorConfigurationError(
                "Les pressions doivent etre strictement "
                "decroissantes entre les effets."
            )

        if pressures[0] >= self.steam_pressure_MPa_abs:
            raise EvaporatorConfigurationError(
                "La pression du premier effet doit etre "
                "inferieure a celle de la vapeur chauffante."
            )

        if not math.isclose(
            pressures[-1],
            self.last_effect_pressure_MPa_abs,
            rel_tol=self.tolerance,
            abs_tol=self.tolerance,
        ):
            raise EvaporatorConfigurationError(
                "La derniere pression doit correspondre "
                "a last_effect_pressure_MPa_abs."
            )

        self.effect_pressures_MPa_abs = pressures

    def _validate_weights(self):

        if self.evaporation_weights is None:
            return

        weights = [
            _positive(w, "evaporation_weight")
            for w in self.evaporation_weights
        ]

        if len(weights) != self.number_of_effects:
            raise EvaporatorConfigurationError(
                "Le nombre de poids doit correspondre "
                "au nombre d'effets."
            )

        self.evaporation_weights = weights

    def _validate_bpe(self):

        if isinstance(self.bpe_C, (int, float)):
            self.bpe_C = _nonnegative(
                self.bpe_C,
                "bpe_C",
            )
            return

        values = [
            _nonnegative(value, "bpe_C")
            for value in self.bpe_C
        ]

        if len(values) != self.number_of_effects:
            raise EvaporatorConfigurationError(
                "Le nombre de valeurs BPE doit correspondre "
                "au nombre d'effets."
            )

        self.bpe_C = values


# ============================================================
# 6. RESULTATS D'UN EFFET
# ============================================================

@dataclass
class EvaporatorEffectResult:
    """Resultat de calcul d'un effet."""

    effect_number: int

    pressure_MPa_abs: float

    saturation_temperature_C: Optional[float]

    boiling_temperature_C: Optional[float]

    bpe_C: float

    inlet: EvaporatorStream

    outlet: EvaporatorStream

    evaporated_water: float

    evaporation_fraction: float

    latent_heat_kJ_kg: Optional[float] = None

    thermal_duty_kW: Optional[float] = None

    heat_transfer_area_m2: Optional[float] = None

    mass_balance_residual: float = 0.0

    def to_dict(self) -> dict:

        return {
            "effect_number": self.effect_number,
            "pressure_MPa_abs": self.pressure_MPa_abs,
            "saturation_temperature_C": (
                self.saturation_temperature_C
            ),
            "boiling_temperature_C": self.boiling_temperature_C,
            "bpe_C": self.bpe_C,
            "inlet": self.inlet.to_dict(),
            "outlet": self.outlet.to_dict(),
            "evaporated_water": self.evaporated_water,
            "evaporation_fraction": self.evaporation_fraction,
            "latent_heat_kJ_kg": self.latent_heat_kJ_kg,
            "thermal_duty_kW": self.thermal_duty_kW,
            "heat_transfer_area_m2": self.heat_transfer_area_m2,
            "mass_balance_residual": self.mass_balance_residual,
        }


# ============================================================
# 7. RESULTATS GLOBAUX
# ============================================================

@dataclass
class EvaporatorResult:
    """Resultat global de la batterie d'evaporation."""

    inlet: EvaporatorStream

    outlet: EvaporatorStream

    effects: list[EvaporatorEffectResult]

    total_evaporated_water: float

    total_thermal_duty_kW: Optional[float]

    equivalent_single_effect_steam_kg_h: Optional[float]

    overall_mass_balance_residual: float

    mass_balance_closed: bool

    target_concentration: float

    achieved_concentration: float

    concentration_reached: bool

    warnings: list[str] = field(default_factory=list)

    @property
    def number_of_effects(self) -> int:
        return len(self.effects)

    @property
    def total_inlet_flow(self) -> float:
        return self.inlet.total_flow

    @property
    def total_outlet_flow(self) -> float:
        return self.outlet.total_flow

    @property
    def total_soluble_solids(self) -> float:
        return self.inlet.soluble_solids

    @property
    def water_evaporation_ratio(self) -> float:
        if self.inlet.water <= 0:
            return 0.0

        return self.total_evaporated_water / self.inlet.water

    def to_dict(self) -> dict:

        return {
            "number_of_effects": self.number_of_effects,
            "inlet": self.inlet.to_dict(),
            "outlet": self.outlet.to_dict(),
            "total_evaporated_water": self.total_evaporated_water,
            "total_thermal_duty_kW": self.total_thermal_duty_kW,
            "equivalent_single_effect_steam_kg_h": (
                self.equivalent_single_effect_steam_kg_h
            ),
            "overall_mass_balance_residual": (
                self.overall_mass_balance_residual
            ),
            "mass_balance_closed": self.mass_balance_closed,
            "target_concentration": self.target_concentration,
            "achieved_concentration": self.achieved_concentration,
            "concentration_reached": self.concentration_reached,
            "water_evaporation_ratio": self.water_evaporation_ratio,
            "effects": [
                effect.to_dict()
                for effect in self.effects
            ],
            "warnings": self.warnings,
        }


# ============================================================
# 8. INTERFACE AVEC THERMODYNAMICS.PY
# ============================================================

def _get_saturation_temperature(
    pressure_MPa_abs: float,
) -> Optional[float]:
    """
    Recupere la temperature de saturation depuis thermodynamics.py.

    Le modele massique reste utilisable meme si le module
    thermodynamique n'est pas disponible.
    """

    try:
        from .thermodynamics import saturation_temperature

        return float(
            saturation_temperature(pressure_MPa_abs)
        )

    except ImportError:
        return None

    except Exception:
        return None


def _get_latent_heat(
    pressure_MPa_abs: float,
) -> Optional[float]:
    """
    Recupere la chaleur latente de vaporisation en kJ/kg.

    Necessite la fonction latent_heat_vaporization() de
    thermodynamics.py.
    """

    try:
        from .thermodynamics import latent_heat_vaporization

        value = latent_heat_vaporization(
            pressure_MPa_abs
        )

        return _positive(
            value,
            "latent_heat_kJ_kg",
        )

    except ImportError:
        return None

    except Exception:
        return None


# ============================================================
# 9. PROFIL DE PRESSION
# ============================================================

def generate_pressure_profile(
    config: EvaporatorConfig,
) -> list[float]:
    """
    Genere un profil logarithmique de pression absolue.

    Les pressions sont decroissantes entre le premier effet
    et le dernier effet.

    Si les pressions individuelles sont fournies dans la
    configuration, elles sont conservees.
    """

    if config.effect_pressures_MPa_abs is not None:
        return list(config.effect_pressures_MPa_abs)

    n = config.number_of_effects

    first_pressure = (
        config.steam_pressure_MPa_abs
        + (config.last_effect_pressure_MPa_abs
           - config.steam_pressure_MPa_abs)
        / n
    )

    last_pressure = config.last_effect_pressure_MPa_abs

    if n == 1:
        return [last_pressure]

    ratio = last_pressure / first_pressure

    pressures = [
        first_pressure * ratio ** (
            i / (n - 1)
        )
        for i in range(n)
    ]

    return pressures


# ============================================================
# 10. REPARTITION DE L'EVAPORATION
# ============================================================

def calculate_required_evaporation(
    feed: EvaporatorStream,
    target_soluble_solids_fraction: float,
) -> float:
    """
    Calcule la quantite totale d'eau a evapor er.

    Hypotheses :
        - Les solides solubles sont conserves.
        - Les solides insolubles sont conserves.
        - Seule l'eau est evaporee.
        - La concentration cible est definie sur la phase
          eau + solides solubles.

    Formule :

        W_final = S * (1 - x_target) / x_target

        E = W_initial - W_final

    Avec :
        W = masse d'eau
        S = masse de solides solubles
        E = eau evaporee
    """

    target = _validate_fraction(
        target_soluble_solids_fraction,
        "target_soluble_solids_fraction",
    )

    soluble_solids = feed.soluble_solids

    if soluble_solids <= 0:
        raise EvaporatorInputError(
            "La liqueur doit contenir des solides solubles."
        )

    initial_concentration = (
        feed.soluble_solids_fraction
    )

    if target < initial_concentration - DEFAULT_TOLERANCE:
        raise EvaporatorInputError(
            "La concentration cible est inferieure "
            "a la concentration initiale. "
            "Une evaporation ne peut pas diluer la liqueur."
        )

    final_water = (
        soluble_solids * (1.0 - target) / target
    )

    evaporated_water = feed.water - final_water

    if evaporated_water < -DEFAULT_TOLERANCE:
        raise EvaporatorInputError(
            "L'eau a evapor er serait negative."
        )

    return max(0.0, evaporated_water)


def distribute_evaporation(
    total_evaporation: float,
    number_of_effects: int,
    weights: Optional[Sequence[float]] = None,
) -> list[float]:
    """
    Repartit l'eau a evapor er entre les effets.

    Par defaut : repartition uniforme.

    Cette repartition est une hypothese de calcul, pas le
    resultat d'un solveur thermique.
    """

    total = _nonnegative(
        total_evaporation,
        "total_evaporation",
    )

    n = _validate_integer(
        number_of_effects,
        "number_of_effects",
    )

    if weights is None:
        weights = [1.0] * n

    if len(weights) != n:
        raise EvaporatorInputError(
            "Le nombre de poids doit etre egal au nombre d'effets."
        )

    validated_weights = [
        _positive(w, "weight")
        for w in weights
    ]

    weight_sum = sum(validated_weights)

    distribution = [
        total * weight / weight_sum
        for weight in validated_weights
    ]

    # Correction numerique pour garantir la conservation.
    distribution[-1] += total - sum(distribution)

    return distribution


# ============================================================
# 11. CONVERSION DES ENTREES
# ============================================================

def _convert_feed(feed) -> EvaporatorStream:
    """
    Accepte :
        - EvaporatorStream
        - MaterialStream compatible
        - dictionnaire de constituants
    """

    if isinstance(feed, EvaporatorStream):
        return feed

    values = {}

    for component in COMPONENTS:

        if isinstance(feed, dict):
            value = feed.get(component, None)
        else:
            value = getattr(feed, component, None)

        if value is None:
            if component in (
                "reducing_sugars",
                "soluble_non_sugars",
                "insoluble_solids",
            ):
                value = 0.0
            else:
                raise EvaporatorInputError(
                    f"Constituant obligatoire absent : {component}"
                )

        values[component] = _nonnegative(
            value,
            component,
        )

    return EvaporatorStream(**values)


# ============================================================
# 12. CALCUL D'UN EFFET
# ============================================================

def calculate_evaporator_effect(
    inlet: EvaporatorStream,
    evaporated_water: float,
    effect_number: int,
    pressure_MPa_abs: float,
    bpe_C: float = 0.0,
    overall_heat_transfer_coefficient_W_m2_K: Optional[
        float
    ] = None,
    lmtd_K: Optional[float] = None,
) -> EvaporatorEffectResult:
    """
    Calcule le bilan massique d'un effet.

    Seule l'eau est retiree du flux.
    """

    evaporation = _nonnegative(
        evaporated_water,
        "evaporated_water",
    )

    pressure = _positive(
        pressure_MPa_abs,
        "pressure_MPa_abs",
    )

    bpe = _nonnegative(
        bpe_C,
        "bpe_C",
    )

    if evaporation > inlet.water + DEFAULT_TOLERANCE:
        raise EvaporatorBalanceError(
            f"Effet {effect_number} : evaporation superieure "
            "a l'eau disponible."
        )

    evaporation = min(evaporation, inlet.water)

    outlet = EvaporatorStream(
        water=max(0.0, inlet.water - evaporation),
        sucrose=inlet.sucrose,
        reducing_sugars=inlet.reducing_sugars,
        soluble_non_sugars=inlet.soluble_non_sugars,
        insoluble_solids=inlet.insoluble_solids,
    )

    residual = (
        inlet.total_flow
        - outlet.total_flow
        - evaporation
    )

    saturation_temperature = (
        _get_saturation_temperature(pressure)
    )

    boiling_temperature = None

    if saturation_temperature is not None:
        boiling_temperature = (
            saturation_temperature + bpe
        )

    latent_heat = _get_latent_heat(pressure)

    thermal_duty = None
    heat_transfer_area = None

    if latent_heat is not None:
        thermal_duty = (
            evaporation * latent_heat / 3600.0
        )

    if (
        thermal_duty is not None
        and overall_heat_transfer_coefficient_W_m2_K
        is not None
        and lmtd_K is not None
    ):

        U = _positive(
            overall_heat_transfer_coefficient_W_m2_K,
            "overall_heat_transfer_coefficient_W_m2_K",
        )

        delta_T = _positive(
            lmtd_K,
            "lmtd_K",
        )

        # Q est en kW, conversion en W.
        heat_transfer_area = (
            thermal_duty * 1000.0
            / (U * delta_T)
        )

    return EvaporatorEffectResult(
        effect_number=effect_number,
        pressure_MPa_abs=pressure,
        saturation_temperature_C=saturation_temperature,
        boiling_temperature_C=boiling_temperature,
        bpe_C=bpe,
        inlet=inlet,
        outlet=outlet,
        evaporated_water=evaporation,
        evaporation_fraction=(
            evaporation / inlet.water
            if inlet.water > 0 else 0.0
        ),
        latent_heat_kJ_kg=latent_heat,
        thermal_duty_kW=thermal_duty,
        heat_transfer_area_m2=heat_transfer_area,
        mass_balance_residual=residual,
    )


# ============================================================
# 13. CALCUL DE LA BATTERIE COMPLETE
# ============================================================

def calculate_evaporation_battery(
    feed,
    config: Optional[EvaporatorConfig] = None,
) -> EvaporatorResult:
    """
    Calcule une batterie d'evaporation multi-effets.

    Parametres
    ----------
    feed:
        Flux d'alimentation.

    config:
        Configuration de la batterie.

    Retour
    ------
    EvaporatorResult

    Exemple
    -------
    feed = EvaporatorStream(
        water=3000,
        sucrose=6000,
        reducing_sugars=200,
        soluble_non_sugars=800,
    )

    config = EvaporatorConfig(
        number_of_effects=4,
        target_soluble_solids_fraction=0.80,
    )

    result = calculate_evaporation_battery(feed, config)
    """

    if config is None:
        config = EvaporatorConfig()

    if not isinstance(config, EvaporatorConfig):
        raise EvaporatorInputError(
            "config doit etre un objet EvaporatorConfig."
        )

    inlet = _convert_feed(feed)

    target = config.target_soluble_solids_fraction

    total_evaporation = calculate_required_evaporation(
        inlet,
        target,
    )

    pressures = generate_pressure_profile(config)

    weights = config.evaporation_weights

    evaporation_distribution = distribute_evaporation(
        total_evaporation,
        config.number_of_effects,
        weights,
    )

    effects = []
    current_stream = inlet

    warnings = [
        "La repartition de l'evaporation est imposee par "
        "des poids et non determinee par un solveur thermique.",
        "La BPE est une donnee d'entree facultative. "
        "Elle n'est pas calculee a partir de la composition.",
        "Les pertes thermiques et les pertes de produit "
        "ne sont pas modelisees.",
        "La consommation reelle de vapeur ne peut pas etre "
        "deduite de la seule somme des charges thermiques.",
    ]

    bpe_values = (
        [config.bpe_C] * config.number_of_effects
        if isinstance(config.bpe_C, (int, float))
        else list(config.bpe_C)
    )

    for index in range(config.number_of_effects):

        effect_result = calculate_evaporator_effect(
            inlet=current_stream,
            evaporated_water=evaporation_distribution[index],
            effect_number=index + 1,
            pressure_MPa_abs=pressures[index],
            bpe_C=bpe_values[index],
            overall_heat_transfer_coefficient_W_m2_K=(
                config.overall_heat_transfer_coefficient_W_m2_K
            ),
            lmtd_K=config.lmtd_K,
        )

        effects.append(effect_result)

        current_stream = effect_result.outlet

    outlet = current_stream

    # Bilan global.
    residual = (
        inlet.total_flow
        - outlet.total_flow
        - total_evaporation
    )

    mass_balance_closed = (
        abs(residual)
        <= config.tolerance * max(1.0, inlet.total_flow)
    )

    if not mass_balance_closed:
        raise EvaporatorBalanceError(
            f"Bilan global non ferme : residuel = {residual} kg/h."
        )

    # Concentration finale.
    achieved_concentration = (
        outlet.soluble_solids_fraction
    )

    concentration_reached = math.isclose(
        achieved_concentration,
        target,
        rel_tol=config.tolerance,
        abs_tol=config.tolerance,
    )

    if not concentration_reached:
        warnings.append(
            "La concentration finale differe de la cible "
            "au-dela de la tolerance."
        )

    # Charge thermique totale estimee.
    duties = [
        effect.thermal_duty_kW
        for effect in effects
    ]

    if all(duty is not None for duty in duties):
        total_thermal_duty = sum(duties)
    else:
        total_thermal_duty = None

        warnings.append(
            "Charge thermique indisponible pour au moins un effet. "
            "Verifier thermodynamics.py et la dependance iapws."
        )

    # Equivalent vapeur d'un systeme a simple effet.
    # Ce resultat n'est PAS la consommation reelle de la batterie.
    equivalent_steam = None

    steam_latent_heat = _get_latent_heat(
        config.steam_pressure_MPa_abs
    )

    if (
        total_thermal_duty is not None
        and steam_latent_heat is not None
    ):

        equivalent_steam = (
            total_thermal_duty * 3600.0
            / steam_latent_heat
        )

        warnings.append(
            "La vapeur equivalente est une estimation "
            "a simple effet. Elle ne represente pas la "
            "consommation reelle d'une batterie multi-effets."
        )

    return EvaporatorResult(
        inlet=inlet,
        outlet=outlet,
        effects=effects,
        total_evaporated_water=total_evaporation,
        total_thermal_duty_kW=total_thermal_duty,
        equivalent_single_effect_steam_kg_h=equivalent_steam,
        overall_mass_balance_residual=residual,
        mass_balance_closed=mass_balance_closed,
        target_concentration=target,
        achieved_concentration=achieved_concentration,
        concentration_reached=concentration_reached,
        warnings=warnings,
    )


# ============================================================
# 14. RAPPORT DE SIMULATION
# ============================================================

def print_evaporator_report(
    result: EvaporatorResult,
) -> None:
    """Affiche les resultats de la batterie."""

    print()
    print("=" * 76)
    print("SUGAR PROCESS SIMULATOR")
    print("RAPPORT DE LA BATTERIE D'EVAPORATION")
    print("=" * 76)

    print(
        f"Nombre d'effets : {result.number_of_effects}"
    )

    print(
        f"Debit entrant : {result.inlet.total_flow:.3f} kg/h"
    )

    print(
        f"Debit sortant : {result.outlet.total_flow:.3f} kg/h"
    )

    print(
        f"Eau evaporee : {result.total_evaporated_water:.3f} kg/h"
    )

    print(
        f"Concentration initiale : "
        f"{result.inlet.soluble_solids_fraction * 100:.3f} %"
    )

    print(
        f"Concentration finale : "
        f"{result.achieved_concentration * 100:.3f} %"
    )

    print(
        f"Concentration cible : "
        f"{result.target_concentration * 100:.3f} %"
    )

    print()
    print("-" * 76)
    print("DETAIL PAR EFFET")
    print("-" * 76)

    header = (
        f"{'Effet':<8}"
        f"{'Pression':<14}"
        f"{'Eau evaporee':<18}"
        f"{'Concentration':<18}"
        f"{'T ebullition':<16}"
    )

    print(header)
    print("-" * 76)

    for effect in result.effects:

        temperature = (
            f"{effect.boiling_temperature_C:.2f}"
            if effect.boiling_temperature_C is not None
            else "N/D"
        )

        print(
            f"{effect.effect_number:<8}"
            f"{effect.pressure_MPa_abs:<14.5f}"
            f"{effect.evaporated_water:<18.3f}"
            f"{effect.outlet.soluble_solids_fraction * 100:<18.3f}"
            f"{temperature:<16}"
        )

    print()
    print("-" * 76)
    print("RESULTATS THERMIQUES")
    print("-" * 76)

    if result.total_thermal_duty_kW is not None:
        print(
            f"Charge thermique estimee : "
            f"{result.total_thermal_duty_kW:.3f} kW"
        )
    else:
        print("Charge thermique estimee : indisponible")

    if result.equivalent_single_effect_steam_kg_h is not None:
        print(
            f"Vapeur equivalente simple effet : "
            f"{result.equivalent_single_effect_steam_kg_h:.3f} kg/h"
        )
    else:
        print("Vapeur equivalente : indisponible")

    print()
    print("-" * 76)
    print("BILAN MASSIQUE")

    print(
        f"Residuel global : "
        f"{result.overall_mass_balance_residual:.10f} kg/h"
    )

    print(
        f"Fermeture du bilan : "
        f"{'OUI' if result.mass_balance_closed else 'NON'}"
    )

    if result.warnings:

        print()
        print("AVERTISSEMENTS")

        for warning in result.warnings:
            print(f"- {warning}")

    print("=" * 76)
    print()


# ============================================================
# 15. DEMONSTRATION
# ============================================================

def run_evaporator_demo() -> EvaporatorResult:
    """Demonstration avec une alimentation industrielle fictive."""

    feed = EvaporatorStream(
        water=3000.0,
        sucrose=6000.0,
        reducing_sugars=200.0,
        soluble_non_sugars=800.0,
        insoluble_solids=0.0,
    )

    config = EvaporatorConfig(
        number_of_effects=4,
        feed_configuration="forward_feed",
        steam_pressure_MPa_abs=0.35,
        last_effect_pressure_MPa_abs=0.020,
        target_soluble_solids_fraction=0.80,
        evaporation_weights=None,
        bpe_C=0.0,
    )

    result = calculate_evaporation_battery(
        feed=feed,
        config=config,
    )

    print_evaporator_report(result)

    return result


if __name__ == "__main__":
    run_evaporator_demo()
