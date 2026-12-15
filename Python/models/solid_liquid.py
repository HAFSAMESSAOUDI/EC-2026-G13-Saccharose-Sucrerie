
"""
models/solid_liquid.py
============================================================

Equilibres solide-liquide du saccharose pour
SUGAR PROCESS SIMULATOR.

Fonctionnalités
---------------
1. Conversion des unités de solubilité.
2. Interpolation de la solubilité en fonction de la température.
3. Calcul de la concentration à saturation.
4. Calcul du rapport et du degré de sursaturation.
5. Classification de l'état de saturation.
6. Analyse complète de la sursaturation.
7. Bilan simplifié cristaux / liqueur mère.

Convention de solubilité
------------------------
La solubilité est exprimée en :

    kg de saccharose / kg d'eau pure

La température est exprimée en °C.

Limites scientifiques
---------------------
- Aucune donnée expérimentale n'est inventée ou intégrée par défaut.
- L'interpolation est linéaire entre les points fournis.
- Aucune extrapolation n'est autorisée.
- Le modèle de cristallisation est un bilan simplifié à l'équilibre.
- La cinétique de nucléation et de croissance cristalline n'est
  pas calculée dans ce module.

Python : 3.11+
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Sequence


# ============================================================
# EXCEPTIONS
# ============================================================

class SolidLiquidError(Exception):
    """Erreur générale du module d'équilibre solide-liquide."""


class SolubilityDataError(SolidLiquidError):
    """Données de solubilité absentes ou incorrectes."""


class SolubilityRangeError(SolidLiquidError):
    """Température hors du domaine expérimental disponible."""


class SolidLiquidInputError(SolidLiquidError):
    """Paramètre d'entrée physiquement ou numériquement invalide."""


class CrystallizationBalanceError(SolidLiquidError):
    """Erreur dans le bilan simplifié de cristallisation."""


# ============================================================
# VALIDATION
# ============================================================

def _finite_number(value: float, name: str) -> float:
    """Vérifie qu'une valeur est numérique et finie."""
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise SolidLiquidInputError(
            f"{name} doit être une valeur numérique."
        ) from exc

    if not isfinite(result):
        raise SolidLiquidInputError(
            f"{name} doit être une valeur finie."
        )

    return result


def _non_negative(value: float, name: str) -> float:
    """Vérifie qu'une valeur est positive ou nulle."""
    result = _finite_number(value, name)

    if result < 0:
        raise SolidLiquidInputError(
            f"{name} doit être supérieur ou égal à zéro."
        )

    return result


# ============================================================
# DONNÉES EXPÉRIMENTALES DE SOLUBILITÉ
# ============================================================

@dataclass(frozen=True)
class SolubilityTable:
    """
    Tableau expérimental de solubilité du saccharose.

    temperatures_C :
        Températures expérimentales en °C.

    solubilities_kg_per_kg_water :
        Solubilités correspondantes en
        kg saccharose / kg eau pure.

    Les températures doivent être strictement croissantes.
    Au moins deux points expérimentaux sont nécessaires.
    """

    temperatures_C: tuple[float, ...]
    solubilities_kg_per_kg_water: tuple[float, ...]

    def __post_init__(self) -> None:
        temperatures = tuple(
            _finite_number(value, "Température expérimentale")
            for value in self.temperatures_C
        )

        solubilities = tuple(
            _finite_number(value, "Solubilité expérimentale")
            for value in self.solubilities_kg_per_kg_water
        )

        if len(temperatures) < 2:
            raise SolubilityDataError(
                "Le tableau doit contenir au moins deux températures."
            )

        if len(temperatures) != len(solubilities):
            raise SolubilityDataError(
                "Les listes de températures et de solubilités "
                "doivent avoir la même longueur."
            )

        if any(
            temperatures[i] >= temperatures[i + 1]
            for i in range(len(temperatures) - 1)
        ):
            raise SolubilityDataError(
                "Les températures doivent être strictement croissantes."
            )

        if any(value <= 0 for value in solubilities):
            raise SolubilityDataError(
                "Les solubilités expérimentales doivent être strictement "
                "positives."
            )

        object.__setattr__(self, "temperatures_C", temperatures)
        object.__setattr__(
            self,
            "solubilities_kg_per_kg_water",
            solubilities,
        )

    @property
    def minimum_temperature_C(self) -> float:
        return self.temperatures_C[0]

    @property
    def maximum_temperature_C(self) -> float:
        return self.temperatures_C[-1]


# ============================================================
# RÉSULTATS STRUCTURÉS
# ============================================================

@dataclass(frozen=True)
class SolubilityResult:
    """Résultat d'un calcul de solubilité."""

    temperature_C: float
    solubility_kg_per_kg_water: float
    method: str
    lower_temperature_C: float
    upper_temperature_C: float

    @property
    def solubility_g_per_100g_water(self) -> float:
        return self.solubility_kg_per_kg_water * 100.0

    def to_dict(self) -> dict:
        return {
            "temperature_C": self.temperature_C,
            "solubility_kg_per_kg_water":
                self.solubility_kg_per_kg_water,
            "solubility_g_per_100g_water":
                self.solubility_g_per_100g_water,
            "method": self.method,
            "lower_temperature_C": self.lower_temperature_C,
            "upper_temperature_C": self.upper_temperature_C,
        }


@dataclass(frozen=True)
class SupersaturationAnalysis:
    """Résultats de l'analyse de sursaturation."""

    temperature_C: float
    sucrose_concentration_kg_per_kg_water: float
    saturation_concentration_kg_per_kg_water: float
    supersaturation_ratio: float
    supersaturation_degree: float
    supersaturation_percentage: float
    saturation_state: str

    def to_dict(self) -> dict:
        return {
            "temperature_C": self.temperature_C,
            "sucrose_concentration_kg_per_kg_water":
                self.sucrose_concentration_kg_per_kg_water,
            "saturation_concentration_kg_per_kg_water":
                self.saturation_concentration_kg_per_kg_water,
            "supersaturation_ratio": self.supersaturation_ratio,
            "supersaturation_degree": self.supersaturation_degree,
            "supersaturation_percentage":
                self.supersaturation_percentage,
            "saturation_state": self.saturation_state,
        }


@dataclass(frozen=True)
class CrystallizationMassBalance:
    """
    Bilan simplifié de cristallisation.

    Toutes les masses sont exprimées dans la même unité,
    par exemple kg/h.
    """

    feed_water: float
    feed_sucrose: float
    feed_reducing_sugars: float
    feed_soluble_non_sugars: float
    feed_insoluble_solids: float

    evaporated_water: float
    mother_liquor_water: float
    mother_liquor_sucrose: float
    mother_liquor_reducing_sugars: float
    mother_liquor_soluble_non_sugars: float
    mother_liquor_insoluble_solids: float

    crystal_mass: float
    mother_liquor_mass: float
    vapor_mass: float
    total_output_mass: float

    sucrose_recovery: float
    overall_mass_residual: float
    water_balance_residual: float
    sucrose_balance_residual: float

    def to_dict(self) -> dict:
        return {
            name: getattr(self, name)
            for name in self.__dataclass_fields__
        }


# ============================================================
# CONVERSIONS DE SOLUBILITÉ
# ============================================================

def g_per_100g_water_to_kg_per_kg_water(
    solubility_g_per_100g_water: float,
) -> float:
    """
    Convertit g saccharose / 100 g eau en
    kg saccharose / kg eau.
    """
    value = _non_negative(
        solubility_g_per_100g_water,
        "Solubilité en g/100 g d'eau",
    )
    return value / 100.0


def kg_per_kg_water_to_g_per_100g_water(
    solubility_kg_per_kg_water: float,
) -> float:
    """Conversion inverse."""
    value = _non_negative(
        solubility_kg_per_kg_water,
        "Solubilité en kg/kg d'eau",
    )
    return value * 100.0


# ============================================================
# SOLUBILITÉ EN FONCTION DE LA TEMPÉRATURE
# ============================================================

def calculate_solubility(
    temperature_C: float,
    table: SolubilityTable,
) -> SolubilityResult:
    """
    Calcule la solubilité par interpolation linéaire.

    Aucune extrapolation n'est autorisée.

    Paramètres
    ----------
    temperature_C :
        Température de la solution en °C.

    table :
        Tableau expérimental SolubilityTable.

    Retour
    ------
    SolubilityResult
    """
    temperature = _finite_number(
        temperature_C,
        "Température",
    )

    if not isinstance(table, SolubilityTable):
        raise SolubilityDataError(
            "Un objet SolubilityTable valide est obligatoire."
        )

    if not (
        table.minimum_temperature_C
        <= temperature
        <= table.maximum_temperature_C
    ):
        raise SolubilityRangeError(
            f"Température {temperature:.3f} °C hors du domaine "
            f"expérimental [{table.minimum_temperature_C:.3f}, "
            f"{table.maximum_temperature_C:.3f}] °C."
        )

    temperatures = table.temperatures_C
    solubilities = table.solubilities_kg_per_kg_water

    # Cas d'une température exactement égale à un point expérimental.
    for index, value in enumerate(temperatures):
        if temperature == value:
            return SolubilityResult(
                temperature_C=temperature,
                solubility_kg_per_kg_water=solubilities[index],
                method="experimental_point",
                lower_temperature_C=value,
                upper_temperature_C=value,
            )

    # Recherche de l'intervalle d'interpolation.
    for index in range(len(temperatures) - 1):
        t1 = temperatures[index]
        t2 = temperatures[index + 1]

        if t1 < temperature < t2:
            s1 = solubilities[index]
            s2 = solubilities[index + 1]

            fraction = (temperature - t1) / (t2 - t1)
            solubility = s1 + fraction * (s2 - s1)

            return SolubilityResult(
                temperature_C=temperature,
                solubility_kg_per_kg_water=solubility,
                method="linear_interpolation",
                lower_temperature_C=t1,
                upper_temperature_C=t2,
            )

    raise SolubilityDataError(
        "Impossible de déterminer l'intervalle de solubilité."
    )


def calculate_saturated_mass_fraction(
    solubility_kg_per_kg_water: float,
) -> float:
    """
    Fraction massique de saccharose dans une solution saturée.

    w_sucrose = S / (1 + S)

    où S est exprimé en kg saccharose/kg eau.
    """
    solubility = _non_negative(
        solubility_kg_per_kg_water,
        "Solubilité",
    )

    return solubility / (1.0 + solubility)


# ============================================================
# CONCENTRATION EN SACCHAROSE
# ============================================================

def calculate_sucrose_concentration(
    sucrose_mass: float,
    water_mass: float,
) -> float:
    """
    Calcule la concentration sur base eau :

        C = masse saccharose / masse eau

    Résultat : kg saccharose / kg eau.

    Cette grandeur n'est pas la fraction massique dans
    la solution totale.
    """
    sucrose = _non_negative(sucrose_mass, "Masse de saccharose")
    water = _non_negative(water_mass, "Masse d'eau")

    if water <= 0:
        raise SolidLiquidInputError(
            "La masse d'eau doit être strictement positive."
        )

    return sucrose / water


# ============================================================
# SURSATURATION
# ============================================================

def calculate_supersaturation(
    sucrose_concentration_kg_per_kg_water: float,
    solubility_kg_per_kg_water: float,
) -> float:
    """
    Calcule le rapport de sursaturation :

        S_rel = C / C_sat

    Interprétation :
        S_rel < 1 : solution non saturée
        S_rel = 1 : solution saturée
        S_rel > 1 : solution sursaturée
    """
    concentration = _non_negative(
        sucrose_concentration_kg_per_kg_water,
        "Concentration en saccharose",
    )

    solubility = _finite_number(
        solubility_kg_per_kg_water,
        "Solubilité",
    )

    if solubility <= 0:
        raise SolidLiquidInputError(
            "La solubilité doit être strictement positive."
        )

    return concentration / solubility


def classify_saturation(
    supersaturation_ratio: float,
    tolerance: float = 1e-6,
) -> str:
    """
    Classe l'état de saturation.

    tolerance représente une tolérance absolue
    autour du rapport égal à 1.
    """
    ratio = _finite_number(
        supersaturation_ratio,
        "Rapport de sursaturation",
    )
    tol = _finite_number(tolerance, "Tolérance")

    if ratio < 0:
        raise SolidLiquidInputError(
            "Le rapport de sursaturation ne peut pas être négatif."
        )

    if tol < 0:
        raise SolidLiquidInputError(
            "La tolérance ne peut pas être négative."
        )

    if ratio < 1.0 - tol:
        return "undersaturated"

    if ratio > 1.0 + tol:
        return "supersaturated"

    return "saturated"


def analyze_supersaturation(
    temperature_C: float,
    sucrose_mass: float,
    water_mass: float,
    table: SolubilityTable,
    tolerance: float = 1e-6,
) -> SupersaturationAnalysis:
    """
    Réalise une analyse complète de la sursaturation.
    """
    temperature = _finite_number(
        temperature_C,
        "Température",
    )

    concentration = calculate_sucrose_concentration(
        sucrose_mass=sucrose_mass,
        water_mass=water_mass,
    )

    solubility_result = calculate_solubility(
        temperature_C=temperature,
        table=table,
    )

    saturation_concentration = (
        solubility_result.solubility_kg_per_kg_water
    )

    ratio = calculate_supersaturation(
        sucrose_concentration_kg_per_kg_water=concentration,
        solubility_kg_per_kg_water=saturation_concentration,
    )

    degree = ratio - 1.0

    return SupersaturationAnalysis(
        temperature_C=temperature,
        sucrose_concentration_kg_per_kg_water=concentration,
        saturation_concentration_kg_per_kg_water=
            saturation_concentration,
        supersaturation_ratio=ratio,
        supersaturation_degree=degree,
        supersaturation_percentage=degree * 100.0,
        saturation_state=classify_saturation(
            ratio,
            tolerance=tolerance,
        ),
    )


# ============================================================
# BILAN SIMPLIFIÉ DE CRISTALLISATION
# ============================================================

def calculate_crystallization_mass_balance(
    feed_water: float,
    feed_sucrose: float,
    temperature_C: float,
    table: SolubilityTable,
    evaporated_water: float = 0.0,
    feed_reducing_sugars: float = 0.0,
    feed_soluble_non_sugars: float = 0.0,
    feed_insoluble_solids: float = 0.0,
) -> CrystallizationMassBalance:
    """
    Bilan simplifié d'un cristalliseur à l'équilibre.

    Hypothèses
    ----------
    1. Les cristaux sont constitués de saccharose pur.
    2. Les non-sucres solubles restent dans la liqueur mère.
    3. Les solides insolubles restent dans la liqueur mère.
    4. La vapeur évacuée est constituée d'eau pure.
    5. La liqueur mère est saturée uniquement si des cristaux
       peuvent effectivement se former.
    6. Pas d'entraînement de gouttelettes, de pertes ni
       d'accumulation dans l'équipement.

    Si la solution est non saturée après évaporation,
    aucun cristal n'est formé dans ce modèle d'équilibre.

    Toutes les masses doivent utiliser la même unité,
    par exemple kg/h.
    """
    water_in = _non_negative(feed_water, "Eau entrante")
    sucrose_in = _non_negative(feed_sucrose, "Saccharose entrant")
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
    vapor_water = _non_negative(
        evaporated_water,
        "Eau évaporée",
    )

    if vapor_water > water_in:
        raise CrystallizationBalanceError(
            "L'eau évaporée ne peut pas dépasser l'eau entrante."
        )

    water_mother = water_in - vapor_water

    if water_mother <= 0:
        raise CrystallizationBalanceError(
            "La liqueur mère doit contenir une quantité d'eau positive."
        )

    solubility_result = calculate_solubility(
        temperature_C=temperature_C,
        table=table,
    )

    saturation_capacity = (
        solubility_result.solubility_kg_per_kg_water
        * water_mother
    )

    # La quantité dissoute ne peut pas dépasser le saccharose entrant.
    sucrose_mother = min(sucrose_in, saturation_capacity)

    crystal_mass = sucrose_in - sucrose_mother

    mother_liquor_mass = (
        water_mother
        + sucrose_mother
        + reducing_in
        + non_sugars_in
        + insolubles_in
    )

    vapor_mass = vapor_water

    total_output = (
        crystal_mass
        + mother_liquor_mass
        + vapor_mass
    )

    total_input = (
        water_in
        + sucrose_in
        + reducing_in
        + non_sugars_in
        + insolubles_in
    )

    mass_residual = total_input - total_output
    water_residual = water_in - water_mother - vapor_water
    sucrose_residual = sucrose_in - sucrose_mother - crystal_mass

    if sucrose_in > 0:
        sucrose_recovery = crystal_mass / sucrose_in
    else:
        sucrose_recovery = 0.0

    return CrystallizationMassBalance(
        feed_water=water_in,
        feed_sucrose=sucrose_in,
        feed_reducing_sugars=reducing_in,
        feed_soluble_non_sugars=non_sugars_in,
        feed_insoluble_solids=insolubles_in,
        evaporated_water=vapor_water,
        mother_liquor_water=water_mother,
        mother_liquor_sucrose=sucrose_mother,
        mother_liquor_reducing_sugars=reducing_in,
        mother_liquor_soluble_non_sugars=non_sugars_in,
        mother_liquor_insoluble_solids=insolubles_in,
        crystal_mass=crystal_mass,
        mother_liquor_mass=mother_liquor_mass,
        vapor_mass=vapor_mass,
        total_output_mass=total_output,
        sucrose_recovery=sucrose_recovery,
        overall_mass_residual=mass_residual,
        water_balance_residual=water_residual,
        sucrose_balance_residual=sucrose_residual,
    )


# ============================================================
# RAPPORTS
# ============================================================

def print_solubility_report(result: SolubilityResult) -> None:
    """Affiche un rapport de solubilité."""
    print("\n" + "=" * 65)
    print("ÉQUILIBRE SOLIDE-LIQUIDE DU SACCHAROSE")
    print("=" * 65)
    print(f"Température                 : {result.temperature_C:.3f} °C")
    print(
        "Solubilité                  : "
        f"{result.solubility_kg_per_kg_water:.6f} kg/kg eau"
    )
    print(
        "Solubilité                  : "
        f"{result.solubility_g_per_100g_water:.3f} g/100 g eau"
    )
    print(f"Méthode                     : {result.method}")
    print(
        "Intervalle expérimental     : "
        f"{result.lower_temperature_C:.2f} à "
        f"{result.upper_temperature_C:.2f} °C"
    )
    print("=" * 65)


def print_supersaturation_report(
    result: SupersaturationAnalysis,
) -> None:
    """Affiche un rapport de sursaturation."""
    print("\n" + "=" * 65)
    print("ANALYSE DE LA SURSATURATION")
    print("=" * 65)
    print(f"Température                 : {result.temperature_C:.3f} °C")
    print(
        "Concentration réelle        : "
        f"{result.sucrose_concentration_kg_per_kg_water:.6f} kg/kg eau"
    )
    print(
        "Concentration à saturation  : "
        f"{result.saturation_concentration_kg_per_kg_water:.6f} kg/kg eau"
    )
    print(
        f"Rapport de sursaturation    : "
        f"{result.supersaturation_ratio:.6f}"
    )
    print(
        f"Degré de sursaturation      : "
        f"{result.supersaturation_percentage:.3f} %"
    )
    print(f"État                        : {result.saturation_state}")
    print("=" * 65)


# ============================================================
# TESTS INTERNES
# ============================================================

def run_solid_liquid_tests() -> None:
    """
    Tests numériques avec un tableau artificiel.

    IMPORTANT :
    Les données ci-dessous sont uniquement destinées à vérifier
    le fonctionnement mathématique du module. Elles ne constituent
    PAS des données expérimentales de solubilité du saccharose.
    """
    test_table = SolubilityTable(
        temperatures_C=(20.0, 40.0, 60.0),
        solubilities_kg_per_kg_water=(2.0, 2.5, 3.0),
    )

    # Conversion des unités.
    assert abs(
        g_per_100g_water_to_kg_per_kg_water(250.0) - 2.5
    ) < 1e-12

    assert abs(
        kg_per_kg_water_to_g_per_100g_water(2.5) - 250.0
    ) < 1e-12

    # Interpolation.
    result = calculate_solubility(30.0, test_table)
    assert abs(result.solubility_kg_per_kg_water - 2.25) < 1e-12

    # Fraction massique à saturation.
    fraction = calculate_saturated_mass_fraction(2.0)
    assert abs(fraction - (2.0 / 3.0)) < 1e-12

    # Concentration et sursaturation.
    concentration = calculate_sucrose_concentration(
        sucrose_mass=2.5,
        water_mass=1.0,
    )
    assert abs(concentration - 2.5) < 1e-12

    ratio = calculate_supersaturation(
        sucrose_concentration_kg_per_kg_water=2.5,
        solubility_kg_per_kg_water=2.0,
    )
    assert abs(ratio - 1.25) < 1e-12

    assert classify_saturation(0.8) == "undersaturated"
    assert classify_saturation(1.0) == "saturated"
    assert classify_saturation(1.2) == "supersaturated"

    # Analyse complète.
    analysis = analyze_supersaturation(
        temperature_C=40.0,
        sucrose_mass=3.0,
        water_mass=1.0,
        table=test_table,
    )
    assert abs(analysis.supersaturation_ratio - 1.2) < 1e-12
    assert analysis.saturation_state == "supersaturated"

    # Bilan de cristallisation.
    balance = calculate_crystallization_mass_balance(
        feed_water=100.0,
        feed_sucrose=300.0,
        temperature_C=40.0,
        table=test_table,
        evaporated_water=0.0,
        feed_reducing_sugars=5.0,
        feed_soluble_non_sugars=10.0,
    )

    assert abs(balance.crystal_mass - 50.0) < 1e-12
    assert abs(balance.mother_liquor_sucrose - 250.0) < 1e-12
    assert abs(balance.overall_mass_residual) < 1e-9
    assert abs(balance.water_balance_residual) < 1e-9
    assert abs(balance.sucrose_balance_residual) < 1e-9

    # Vérification du refus d'extrapolation.
    try:
        calculate_solubility(10.0, test_table)
    except SolubilityRangeError:
        pass
    else:
        raise AssertionError(
            "Une extrapolation hors du domaine aurait dû être refusée."
        )

    print("Tous les tests de solid_liquid.py sont réussis.")


# ============================================================
# EXÉCUTION DIRECTE
# ============================================================

if __name__ == "__main__":
    run_solid_liquid_tests()
