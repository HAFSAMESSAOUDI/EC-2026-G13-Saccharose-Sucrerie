
"""
models/crystallizer.py
============================================================

Modèle d'un cristalliseur continu sous vide pour
SUGAR PROCESS SIMULATOR.

Version : 1.1.0
Python  : 3.11+

OBJECTIF
--------
Représenter un cristalliseur continu de saccharose en régime
permanent à partir d'un modèle d'équilibre solide-liquide.

FONCTIONNALITÉS
---------------
1. Définition des conditions opératoires.
2. Prise en compte de l'évaporation d'eau sous vide.
3. Prise en compte des cristaux d'ensemencement.
4. Calcul de la solubilité du saccharose.
5. Calcul de la capacité de saturation de la liqueur mère.
6. Calcul de la masse de saccharose dissous.
7. Calcul de la masse de cristaux en sortie.
8. Calcul de la croissance nette des cristaux.
9. Calcul de la récupération nette du saccharose.
10. Identification de la dissolution des semences.
11. Bilans massiques globaux et par constituant.
12. Contrôle de fermeture des bilans.

HYPOTHÈSES
----------
- Régime permanent.
- Cristaux constitués de saccharose pur.
- Liqueur mère saturée si des cristaux sont présents.
- Les non-sucres restent dans la liqueur mère.
- Les solides insolubles restent dans la liqueur mère.
- La vapeur évacuée est constituée d'eau pure.
- Pas d'entraînement de gouttelettes.
- Pas de pertes de matière.
- Pas de réaction chimique.
- Solubilité du saccharose dans l'eau pure.

LIMITES
-------
Ce modèle ne calcule pas encore :
- la nucléation ;
- la cinétique de croissance ;
- la distribution granulométrique ;
- la population de cristaux ;
- la viscosité de la masse cuite ;
- l'effet quantitatif des impuretés sur la solubilité ;
- le bilan énergétique complet.

La pression est enregistrée comme condition opératoire.
L'évaporation reste une donnée d'entrée.

UNITÉS
------
Débits : kg/h
Température : °C
Pression : MPa absolus
Solubilité : kg saccharose/kg eau
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

try:
    from .solid_liquid import (
        SolubilityTable,
        calculate_solubility,
        SolidLiquidError,
    )
except ImportError:
    from solid_liquid import (
        SolubilityTable,
        calculate_solubility,
        SolidLiquidError,
    )


# ============================================================
# EXCEPTIONS
# ============================================================

class CrystallizerError(Exception):
    """Erreur générale du modèle de cristallisation."""


class CrystallizerInputError(CrystallizerError):
    """Paramètre opératoire invalide."""


class CrystallizerBalanceError(CrystallizerError):
    """Erreur de fermeture du bilan massique."""


class CrystallizerSolubilityError(CrystallizerError):
    """Erreur liée aux données de solubilité."""


# ============================================================
# VALIDATION DES DONNÉES
# ============================================================

def _finite_number(value: float, name: str) -> float:
    """Convertit et vérifie une valeur numérique finie."""

    if isinstance(value, bool):
        raise CrystallizerInputError(
            f"{name} ne peut pas être une valeur booléenne."
        )

    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise CrystallizerInputError(
            f"{name} doit être une valeur numérique."
        ) from exc

    if not isfinite(result):
        raise CrystallizerInputError(
            f"{name} doit être une valeur finie."
        )

    return result


def _non_negative(value: float, name: str) -> float:
    """Vérifie qu'une valeur est positive ou nulle."""

    result = _finite_number(value, name)

    if result < 0:
        raise CrystallizerInputError(
            f"{name} doit être supérieur ou égal à zéro."
        )

    return result


def _positive(value: float, name: str) -> float:
    """Vérifie qu'une valeur est strictement positive."""

    result = _finite_number(value, name)

    if result <= 0:
        raise CrystallizerInputError(
            f"{name} doit être strictement positif."
        )

    return result


# ============================================================
# CONFIGURATION DU CRISTALLISEUR
# ============================================================

@dataclass(frozen=True)
class CrystallizerConfig:
    """
    Conditions opératoires du cristalliseur.

    temperature_C :
        Température de cristallisation.

    pressure_MPa_abs :
        Pression absolue du cristalliseur.

    evaporated_water :
        Débit d'eau évaporé.

    seed_crystals :
        Débit de cristaux d'ensemencement.

    balance_tolerance :
        Tolérance absolue de fermeture du bilan massique.
    """

    temperature_C: float
    pressure_MPa_abs: float
    evaporated_water: float = 0.0
    seed_crystals: float = 0.0
    balance_tolerance: float = 1e-7

    def __post_init__(self) -> None:

        temperature = _finite_number(
            self.temperature_C,
            "Température de cristallisation",
        )

        pressure = _positive(
            self.pressure_MPa_abs,
            "Pression absolue",
        )

        evaporation = _non_negative(
            self.evaporated_water,
            "Débit d'eau évaporé",
        )

        seeds = _non_negative(
            self.seed_crystals,
            "Débit de cristaux d'ensemencement",
        )

        tolerance = _positive(
            self.balance_tolerance,
            "Tolérance du bilan",
        )

        if temperature <= 0:
            raise CrystallizerInputError(
                "La température doit être supérieure à 0 °C."
            )

        object.__setattr__(
            self, "temperature_C", temperature
        )
        object.__setattr__(
            self, "pressure_MPa_abs", pressure
        )
        object.__setattr__(
            self, "evaporated_water", evaporation
        )
        object.__setattr__(
            self, "seed_crystals", seeds
        )
        object.__setattr__(
            self, "balance_tolerance", tolerance
        )


# ============================================================
# RÉSULTAT DU CRISTALLISEUR
# ============================================================

@dataclass(frozen=True)
class CrystallizerResult:
    """Résultat complet du calcul du cristalliseur."""

    # Conditions opératoires
    temperature_C: float
    pressure_MPa_abs: float
    evaporated_water: float

    # Alimentation
    feed_water: float
    feed_sucrose: float
    feed_reducing_sugars: float
    feed_soluble_non_sugars: float
    feed_insoluble_solids: float
    seed_crystals: float

    # Équilibre solide-liquide
    solubility_kg_per_kg_water: float
    saturation_capacity: float
    sucrose_concentration_before_crystallization: float
    supersaturation_ratio_before_crystallization: float

    # Liqueur mère
    mother_liquor_water: float
    mother_liquor_sucrose: float
    mother_liquor_reducing_sugars: float
    mother_liquor_soluble_non_sugars: float
    mother_liquor_insoluble_solids: float

    # Produits
    crystal_mass_out: float
    net_crystal_growth: float
    vapor_mass: float
    mother_liquor_mass: float
    total_output_mass: float

    # Performances
    sucrose_recovery: float
    crystal_mass_fraction_in_mother_and_crystals: float
    saturation_state: str

    # Bilans massiques
    total_input_mass: float
    overall_mass_residual: float
    water_balance_residual: float
    sucrose_balance_residual: float
    reducing_sugars_balance_residual: float
    soluble_non_sugars_balance_residual: float
    insoluble_solids_balance_residual: float

    mass_balance_closed: bool

    def to_dict(self) -> dict:
        """Convertit le résultat en dictionnaire."""

        return {
            name: getattr(self, name)
            for name in self.__dataclass_fields__
        }


# ============================================================
# CALCUL DU CRISTALLISEUR
# ============================================================

def calculate_crystallizer(
    feed_water: float,
    feed_sucrose: float,
    solubility_table: SolubilityTable,
    config: CrystallizerConfig,
    feed_reducing_sugars: float = 0.0,
    feed_soluble_non_sugars: float = 0.0,
    feed_insoluble_solids: float = 0.0,
) -> CrystallizerResult:
    """
    Calcule le bilan massique d'un cristalliseur continu.

    Les débits d'entrée doivent être exprimés dans une unité
    cohérente, normalement kg/h.

    La récupération est définie comme la croissance nette
    positive des cristaux rapportée au saccharose entrant.

    Une dissolution nette des semences est conservée dans
    net_crystal_growth, mais ne produit pas une récupération
    négative.
    """

    # --------------------------------------------------------
    # 1. VALIDATION DES OBJETS
    # --------------------------------------------------------

    if not isinstance(config, CrystallizerConfig):
        raise CrystallizerInputError(
            "config doit être un objet CrystallizerConfig."
        )

    if not isinstance(solubility_table, SolubilityTable):
        raise CrystallizerSolubilityError(
            "solubility_table doit être un objet SolubilityTable."
        )

    # --------------------------------------------------------
    # 2. VALIDATION DES DÉBITS
    # --------------------------------------------------------

    water_in = _non_negative(
        feed_water, "Eau entrante"
    )

    sucrose_in = _non_negative(
        feed_sucrose, "Saccharose entrant"
    )

    reducing_in = _non_negative(
        feed_reducing_sugars,
        "Sucres réducteurs entrants",
    )

    non_sugars_in = _non_negative(
        feed_soluble_non_sugars,
        "Non-sucres solubles entrants",
    )

    insolubles_in = _non_negative(
        feed_insoluble_solids,
        "Solides insolubles entrants",
    )

    seeds_in = config.seed_crystals
    evaporated_water = config.evaporated_water

    total_feed = (
        water_in
        + sucrose_in
        + reducing_in
        + non_sugars_in
        + insolubles_in
    )

    if total_feed <= 0:
        raise CrystallizerInputError(
            "Le débit total d'alimentation doit être positif."
        )

    # --------------------------------------------------------
    # 3. BILAN D'EAU
    # --------------------------------------------------------

    if evaporated_water >= water_in:
        raise CrystallizerBalanceError(
            "Le débit d'eau évaporé doit être strictement "
            "inférieur au débit d'eau entrant."
        )

    water_mother = water_in - evaporated_water

    if water_mother <= 0:
        raise CrystallizerBalanceError(
            "La liqueur mère doit conserver une quantité "
            "d'eau strictement positive."
        )

    # --------------------------------------------------------
    # 4. CALCUL DE LA SOLUBILITÉ
    # --------------------------------------------------------

    try:
        solubility_result = calculate_solubility(
            temperature_C=config.temperature_C,
            table=solubility_table,
        )

        solubility = float(
            solubility_result.solubility_kg_per_kg_water
        )

    except SolidLiquidError as exc:
        raise CrystallizerSolubilityError(
            f"Impossible de calculer la solubilité : {exc}"
        ) from exc

    except (AttributeError, TypeError, ValueError) as exc:
        raise CrystallizerSolubilityError(
            f"Résultat de solubilité invalide : {exc}"
        ) from exc

    if not isfinite(solubility) or solubility <= 0:
        raise CrystallizerSolubilityError(
            "La solubilité calculée doit être strictement positive."
        )

    # Capacité maximale de dissolution de la liqueur mère.
    saturation_capacity = solubility * water_mother

    # --------------------------------------------------------
    # 5. ÉQUILIBRE SOLIDE-LIQUIDE
    # --------------------------------------------------------

    # Saccharose total disponible :
    # saccharose dissous de l'alimentation + semences solides.

    total_sucrose_available = sucrose_in + seeds_in

    # Concentration avant cristallisation.
    sucrose_concentration = sucrose_in / water_mother

    supersaturation_ratio = (
        sucrose_concentration / solubility
    )

    # Saccharose restant dissous à l'équilibre.
    sucrose_mother = min(
        total_sucrose_available,
        saturation_capacity,
    )

    # Saccharose solide total en sortie.
    crystal_mass_out = max(
        0.0,
        total_sucrose_available - sucrose_mother,
    )

    # Croissance nette des cristaux.
    #
    # Cette grandeur peut être négative si les semences
    # se dissolvent plus vite que le saccharose ne cristallise.

    net_crystal_growth = (
        crystal_mass_out - seeds_in
    )

    # --------------------------------------------------------
    # 6. BILAN DE LA LIQUEUR MÈRE
    # --------------------------------------------------------

    reducing_mother = reducing_in
    non_sugars_mother = non_sugars_in
    insolubles_mother = insolubles_in

    mother_liquor_mass = (
        water_mother
        + sucrose_mother
        + reducing_mother
        + non_sugars_mother
        + insolubles_mother
    )

    # --------------------------------------------------------
    # 7. BILAN MASSIQUE GLOBAL
    # --------------------------------------------------------

    total_input = (
        water_in
        + sucrose_in
        + reducing_in
        + non_sugars_in
        + insolubles_in
        + seeds_in
    )

    vapor_mass = evaporated_water

    total_output = (
        mother_liquor_mass
        + crystal_mass_out
        + vapor_mass
    )

    overall_residual = (
        total_input - total_output
    )

    # --------------------------------------------------------
    # 8. BILANS PAR CONSTITUANT
    # --------------------------------------------------------

    water_residual = (
        water_in - water_mother - vapor_mass
    )

    sucrose_residual = (
        sucrose_in
        + seeds_in
        - sucrose_mother
        - crystal_mass_out
    )

    reducing_residual = (
        reducing_in - reducing_mother
    )

    non_sugars_residual = (
        non_sugars_in - non_sugars_mother
    )

    insolubles_residual = (
        insolubles_in - insolubles_mother
    )

    residuals = (
        overall_residual,
        water_residual,
        sucrose_residual,
        reducing_residual,
        non_sugars_residual,
        insolubles_residual,
    )

    tolerance = config.balance_tolerance

    mass_balance_closed = all(
        abs(residual) <= tolerance
        for residual in residuals
    )

    if not mass_balance_closed:
        raise CrystallizerBalanceError(
            "Le bilan massique du cristalliseur n'est pas fermé. "
            f"Résidu global : {overall_residual:.8g}"
        )

    # --------------------------------------------------------
    # 9. INDICATEURS DE PERFORMANCE
    # --------------------------------------------------------

    # Récupération nette du saccharose.
    #
    # La croissance nette peut être négative lorsque les
    # semences se dissolvent.
    #
    # Une récupération négative n'a pas de signification
    # physique comme taux de récupération.
    #
    # On borne donc la récupération entre 0 et 1.

    if sucrose_in > 0:

        sucrose_recovery = min(
            1.0,
            max(
                0.0,
                net_crystal_growth / sucrose_in,
            ),
        )

    else:
        sucrose_recovery = 0.0

    # Fraction massique des cristaux dans l'ensemble
    # cristaux + liqueur mère, sans compter la vapeur.

    crystal_and_liquor_mass = (
        crystal_mass_out + mother_liquor_mass
    )

    if crystal_and_liquor_mass > 0:

        crystal_fraction = (
            crystal_mass_out / crystal_and_liquor_mass
        )

    else:
        crystal_fraction = 0.0

    # État de cristallisation.

    if net_crystal_growth > tolerance:
        saturation_state = "crystallization"

    elif net_crystal_growth < -tolerance:
        saturation_state = "seed_dissolution"

    elif crystal_mass_out > tolerance:
        saturation_state = "equilibrium_with_crystals"

    else:
        saturation_state = "no_crystals"

    # --------------------------------------------------------
    # 10. CONSTRUCTION DU RÉSULTAT
    # --------------------------------------------------------

    return CrystallizerResult(
        temperature_C=config.temperature_C,
        pressure_MPa_abs=config.pressure_MPa_abs,
        evaporated_water=evaporated_water,

        feed_water=water_in,
        feed_sucrose=sucrose_in,
        feed_reducing_sugars=reducing_in,
        feed_soluble_non_sugars=non_sugars_in,
        feed_insoluble_solids=insolubles_in,
        seed_crystals=seeds_in,

        solubility_kg_per_kg_water=solubility,
        saturation_capacity=saturation_capacity,

        sucrose_concentration_before_crystallization=(
            sucrose_concentration
        ),

        supersaturation_ratio_before_crystallization=(
            supersaturation_ratio
        ),

        mother_liquor_water=water_mother,
        mother_liquor_sucrose=sucrose_mother,
        mother_liquor_reducing_sugars=reducing_mother,
        mother_liquor_soluble_non_sugars=non_sugars_mother,
        mother_liquor_insoluble_solids=insolubles_mother,

        crystal_mass_out=crystal_mass_out,
        net_crystal_growth=net_crystal_growth,
        vapor_mass=vapor_mass,
        mother_liquor_mass=mother_liquor_mass,
        total_output_mass=total_output,

        sucrose_recovery=sucrose_recovery,

        crystal_mass_fraction_in_mother_and_crystals=(
            crystal_fraction
        ),

        saturation_state=saturation_state,

        total_input_mass=total_input,
        overall_mass_residual=overall_residual,
        water_balance_residual=water_residual,
        sucrose_balance_residual=sucrose_residual,
        reducing_sugars_balance_residual=reducing_residual,
        soluble_non_sugars_balance_residual=non_sugars_residual,
        insoluble_solids_balance_residual=insolubles_residual,

        mass_balance_closed=mass_balance_closed,
    )


# ============================================================
# RAPPORT DU CRISTALLISEUR
# ============================================================

def print_crystallizer_report(
    result: CrystallizerResult,
) -> None:
    """Affiche le rapport détaillé du cristalliseur."""

    print("\n" + "=" * 76)
    print("SUGAR PROCESS SIMULATOR")
    print("RAPPORT DU CRISTALLISEUR")
    print("=" * 76)

    print("\n1. CONDITIONS OPÉRATOIRES")
    print("-" * 76)

    print(
        f"Température                 : "
        f"{result.temperature_C:.3f} °C"
    )

    print(
        f"Pression absolue            : "
        f"{result.pressure_MPa_abs:.6f} MPa"
    )

    print(
        f"Eau évaporée                : "
        f"{result.evaporated_water:.3f} kg/h"
    )

    print("\n2. ÉQUILIBRE SOLIDE-LIQUIDE")
    print("-" * 76)

    print(
        f"Solubilité                   : "
        f"{result.solubility_kg_per_kg_water:.6f} kg/kg eau"
    )

    print(
        f"Capacité de saturation       : "
        f"{result.saturation_capacity:.3f} kg/h"
    )

    print(
        f"Concentration initiale       : "
        f"{result.sucrose_concentration_before_crystallization:.6f}"
    )

    print(
        f"Rapport de sursaturation     : "
        f"{result.supersaturation_ratio_before_crystallization:.6f}"
    )

    print("\n3. PRODUCTION DE CRISTAUX")
    print("-" * 76)

    print(
        f"Ensemencement                : "
        f"{result.seed_crystals:.3f} kg/h"
    )

    print(
        f"Cristaux en sortie           : "
        f"{result.crystal_mass_out:.3f} kg/h"
    )

    print(
        f"Croissance nette             : "
        f"{result.net_crystal_growth:.3f} kg/h"
    )

    print(
        f"Récupération nette           : "
        f"{result.sucrose_recovery * 100:.3f} %"
    )

    print(
        f"État                         : "
        f"{result.saturation_state}"
    )

    if result.net_crystal_growth < 0:
        print(
            "AVERTISSEMENT : dissolution nette des semences."
        )

    print("\n4. LIQUEUR MÈRE")
    print("-" * 76)

    print(
        f"Eau                          : "
        f"{result.mother_liquor_water:.3f} kg/h"
    )

    print(
        f"Saccharose                   : "
        f"{result.mother_liquor_sucrose:.3f} kg/h"
    )

    print(
        f"Sucres réducteurs            : "
        f"{result.mother_liquor_reducing_sugars:.3f} kg/h"
    )

    print(
        f"Non-sucres solubles          : "
        f"{result.mother_liquor_soluble_non_sugars:.3f} kg/h"
    )

    print(
        f"Solides insolubles           : "
        f"{result.mother_liquor_insoluble_solids:.3f} kg/h"
    )

    print(
        f"Masse totale                 : "
        f"{result.mother_liquor_mass:.3f} kg/h"
    )

    print("\n5. BILAN MASSIQUE")
    print("-" * 76)

    print(
        f"Entrées                      : "
        f"{result.total_input_mass:.6f} kg/h"
    )

    print(
        f"Sorties                      : "
        f"{result.total_output_mass:.6f} kg/h"
    )

    print(
        f"Résidu global                : "
        f"{result.overall_mass_residual:.3e} kg/h"
    )

    print(
        f"Résidu eau                   : "
        f"{result.water_balance_residual:.3e} kg/h"
    )

    print(
        f"Résidu saccharose            : "
        f"{result.sucrose_balance_residual:.3e} kg/h"
    )

    print(
        f"Bilan fermé                  : "
        f"{'OUI' if result.mass_balance_closed else 'NON'}"
    )

    print("=" * 76)


# ============================================================
# TESTS FONCTIONNELS
# ============================================================

def run_crystallizer_tests() -> None:
    """
    Tests fonctionnels avec des données artificielles.

    Ces données vérifient le fonctionnement numérique.
    Elles ne constituent pas une validation expérimentale.
    """

    table = SolubilityTable(
        temperatures_C=(20.0, 40.0, 60.0),
        solubilities_kg_per_kg_water=(2.0, 2.5, 3.0),
    )

    # --------------------------------------------------------
    # TEST 1 : croissance des cristaux
    # --------------------------------------------------------

    config = CrystallizerConfig(
        temperature_C=40.0,
        pressure_MPa_abs=0.020,
        evaporated_water=10.0,
        seed_crystals=5.0,
    )

    result = calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=300.0,
        feed_reducing_sugars=5.0,
        feed_soluble_non_sugars=10.0,
        feed_insoluble_solids=0.0,
        solubility_table=table,
        config=config,
    )

    assert abs(result.mother_liquor_water - 90.0) < 1e-9
    assert abs(result.saturation_capacity - 225.0) < 1e-9
    assert abs(result.crystal_mass_out - 80.0) < 1e-9
    assert abs(result.net_crystal_growth - 75.0) < 1e-9
    assert abs(result.sucrose_recovery - 0.25) < 1e-9
    assert result.mass_balance_closed

    # --------------------------------------------------------
    # TEST 2 : solution non saturée
    # --------------------------------------------------------

    config_undersaturated = CrystallizerConfig(
        temperature_C=40.0,
        pressure_MPa_abs=0.020,
    )

    result_undersaturated = calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=100.0,
        solubility_table=table,
        config=config_undersaturated,
    )

    assert result_undersaturated.crystal_mass_out == 0.0
    assert result_undersaturated.sucrose_recovery == 0.0
    assert result_undersaturated.saturation_state == "no_crystals"
    assert result_undersaturated.mass_balance_closed

    # --------------------------------------------------------
    # TEST 3 : dissolution totale des semences
    # --------------------------------------------------------

    config_dissolution = CrystallizerConfig(
        temperature_C=40.0,
        pressure_MPa_abs=0.020,
        seed_crystals=10.0,
    )

    result_dissolution = calculate_crystallizer(
        feed_water=100.0,
        feed_sucrose=100.0,
        solubility_table=table,
        config=config_dissolution,
    )

    assert result_dissolution.crystal_mass_out == 0.0
    assert result_dissolution.net_crystal_growth == -10.0
    assert result_dissolution.sucrose_recovery == 0.0
    assert result_dissolution.saturation_state == "seed_dissolution"
    assert result_dissolution.mass_balance_closed

    # --------------------------------------------------------
    # TEST 4 : évaporation excessive
    # --------------------------------------------------------

    config_invalid = CrystallizerConfig(
        temperature_C=40.0,
        pressure_MPa_abs=0.020,
        evaporated_water=120.0,
    )

    try:
        calculate_crystallizer(
            feed_water=100.0,
            feed_sucrose=200.0,
            solubility_table=table,
            config=config_invalid,
        )
    except CrystallizerBalanceError:
        pass
    else:
        raise AssertionError(
            "Une évaporation excessive aurait dû être refusée."
        )

    # --------------------------------------------------------
    # TEST 5 : récupération toujours comprise entre 0 et 1
    # --------------------------------------------------------

    assert 0.0 <= result.sucrose_recovery <= 1.0
    assert 0.0 <= result_undersaturated.sucrose_recovery <= 1.0
    assert 0.0 <= result_dissolution.sucrose_recovery <= 1.0

    print("Tous les tests de crystallizer.py sont réussis.")


# ============================================================
# EXÉCUTION DIRECTE
# ============================================================

if __name__ == "__main__":
    run_crystallizer_tests()
