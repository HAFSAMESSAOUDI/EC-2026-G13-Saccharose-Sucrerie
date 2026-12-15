
"""
models/thermodynamics.py
============================================================

Propriétés thermodynamiques de l'eau et de la vapeur d'eau.

Modèle thermodynamique :
    IAPWS-IF97

Domaine :
    Eau et vapeur d'eau, jusqu'au point critique.

Conventions d'unités :
    Pression        : MPa absolus
    Température     : °C
    Enthalpie       : kJ/kg
    Entropie        : kJ/(kg.K)
    Masse volumique : kg/m3
    Chaleur latente : kJ/kg

Dépendance :
    iapws == 1.5.4

Fonctions principales :
    saturation_temperature(P)
    saturation_properties_at_pressure(P)
    latent_heat_vaporization(P)
"""

from __future__ import annotations

from dataclasses import dataclass
import math


# ============================================================
# CONSTANTES IAPWS-IF97
# ============================================================

TRIPLE_POINT_PRESSURE_MPA = 0.000611657
CRITICAL_PRESSURE_MPA = 22.064
CRITICAL_TEMPERATURE_C = 373.946

NUMERICAL_TOLERANCE = 1e-10
KELVIN_TO_CELSIUS = 273.15


# ============================================================
# EXCEPTIONS
# ============================================================

class ThermodynamicsError(Exception):
    """Erreur générale du module thermodynamique."""


class ThermodynamicInputError(ThermodynamicsError):
    """Erreur dans les données thermodynamiques fournies."""


class ThermodynamicRangeError(ThermodynamicsError):
    """Valeur située hors du domaine de validité."""


class ThermodynamicDependencyError(ThermodynamicsError):
    """Dépendance IAPWS indisponible."""


class ThermodynamicCalculationError(ThermodynamicsError):
    """Échec d'un calcul thermodynamique."""


# ============================================================
# STRUCTURE DES PROPRIÉTÉS À SATURATION
# ============================================================

@dataclass(frozen=True)
class SaturationProperties:
    """
    Propriétés thermodynamiques de l'eau à saturation.

    Les propriétés liquide et vapeur correspondent
    respectivement aux états saturés x = 0 et x = 1.
    """

    pressure_MPa_abs: float
    temperature_C: float

    liquid_enthalpy_kj_kg: float
    vapor_enthalpy_kj_kg: float

    liquid_entropy_kj_kg_K: float
    vapor_entropy_kj_kg_K: float

    liquid_density_kg_m3: float
    vapor_density_kg_m3: float

    latent_heat_kj_kg: float


# ============================================================
# VALIDATION DES ENTRÉES
# ============================================================

def _validate_pressure(pressure_MPa_abs: float) -> float:
    """Valide une pression absolue exprimée en MPa."""

    if isinstance(pressure_MPa_abs, bool):
        raise ThermodynamicInputError(
            "La pression ne peut pas être un booléen."
        )

    try:
        pressure = float(pressure_MPa_abs)
    except (TypeError, ValueError, OverflowError):
        raise ThermodynamicInputError(
            "La pression doit être une valeur numérique."
        ) from None

    if not math.isfinite(pressure):
        raise ThermodynamicInputError(
            "La pression doit être finie."
        )

    if pressure < TRIPLE_POINT_PRESSURE_MPA:
        raise ThermodynamicRangeError(
            f"Pression trop faible : {pressure} MPa. "
            f"Minimum IAPWS : {TRIPLE_POINT_PRESSURE_MPA} MPa."
        )

    if pressure >= CRITICAL_PRESSURE_MPA:
        raise ThermodynamicRangeError(
            f"Pression égale ou supérieure à la pression critique "
            f"({CRITICAL_PRESSURE_MPA} MPa). "
            "La saturation liquide-vapeur n'est plus définie."
        )

    return pressure


# ============================================================
# CHARGEMENT DE LA BIBLIOTHÈQUE IAPWS
# ============================================================

def _get_iapws_class():
    """Charge la classe IAPWS97 de manière différée."""

    try:
        from iapws import IAPWS97

    except ImportError as exc:
        raise ThermodynamicDependencyError(
            "La bibliothèque 'iapws' est absente. "
            "Installe-la avec : "
            "python -m pip install iapws==1.5.4"
        ) from exc

    return IAPWS97


# ============================================================
# CALCUL DES PROPRIÉTÉS À SATURATION
# ============================================================

def saturation_properties_at_pressure(
    pressure_MPa_abs: float,
) -> SaturationProperties:
    """
    Calcule les propriétés de l'eau saturée à une pression donnée.

    Paramètre
    ---------
    pressure_MPa_abs : float
        Pression absolue en MPa.

    Retour
    ------
    SaturationProperties
        Propriétés du liquide saturé et de la vapeur saturée.

    Notes
    -----
    Le calcul repose sur IAPWS-IF97 :

        x = 0 : liquide saturé
        x = 1 : vapeur saturée

    Attention :
        IAPWS97 retourne la température en kelvins.
        La conversion en degrés Celsius est effectuée ici.
    """

    pressure = _validate_pressure(pressure_MPa_abs)
    IAPWS97 = _get_iapws_class()

    try:
        # États de saturation
        liquid = IAPWS97(P=pressure, x=0)
        vapor = IAPWS97(P=pressure, x=1)

        # ----------------------------------------------------
        # TEMPÉRATURE : KELVIN VERS DEGRÉS CELSIUS
        # ----------------------------------------------------

        temperature_liquid = (
            float(liquid.T) - KELVIN_TO_CELSIUS
        )

        temperature_vapor = (
            float(vapor.T) - KELVIN_TO_CELSIUS
        )

        if not math.isclose(
            temperature_liquid,
            temperature_vapor,
            rel_tol=0.0,
            abs_tol=1e-6,
        ):
            raise ThermodynamicCalculationError(
                "Incohérence entre les températures de saturation "
                "du liquide et de la vapeur."
            )

        # ----------------------------------------------------
        # ENTHALPIES
        # ----------------------------------------------------

        h_liquid = float(liquid.h)
        h_vapor = float(vapor.h)

        # ----------------------------------------------------
        # ENTROPIES
        # ----------------------------------------------------

        s_liquid = float(liquid.s)
        s_vapor = float(vapor.s)

        # ----------------------------------------------------
        # MASSES VOLUMIQUES
        # ----------------------------------------------------

        rho_liquid = float(liquid.rho)
        rho_vapor = float(vapor.rho)

        # ----------------------------------------------------
        # CHALEUR LATENTE DE VAPORISATION
        # ----------------------------------------------------

        latent_heat = h_vapor - h_liquid

        # ----------------------------------------------------
        # CONTRÔLES NUMÉRIQUES
        # ----------------------------------------------------

        values = [
            temperature_liquid,
            temperature_vapor,
            h_liquid,
            h_vapor,
            s_liquid,
            s_vapor,
            rho_liquid,
            rho_vapor,
            latent_heat,
        ]

        if not all(math.isfinite(value) for value in values):
            raise ThermodynamicCalculationError(
                "IAPWS a retourné une propriété non finie."
            )

        if not (
            0.0 < temperature_liquid < CRITICAL_TEMPERATURE_C
        ):
            raise ThermodynamicCalculationError(
                "Température de saturation hors des limites physiques."
            )

        if latent_heat <= 0.0:
            raise ThermodynamicCalculationError(
                "La chaleur latente calculée doit être positive."
            )

        if rho_liquid <= 0.0 or rho_vapor <= 0.0:
            raise ThermodynamicCalculationError(
                "Les masses volumiques doivent être positives."
            )

        if rho_liquid <= rho_vapor:
            raise ThermodynamicCalculationError(
                "La masse volumique du liquide saturé doit être "
                "supérieure à celle de la vapeur saturée."
            )

        # ----------------------------------------------------
        # CONSTRUCTION DU RÉSULTAT
        # ----------------------------------------------------

        return SaturationProperties(
            pressure_MPa_abs=pressure,
            temperature_C=temperature_liquid,
            liquid_enthalpy_kj_kg=h_liquid,
            vapor_enthalpy_kj_kg=h_vapor,
            liquid_entropy_kj_kg_K=s_liquid,
            vapor_entropy_kj_kg_K=s_vapor,
            liquid_density_kg_m3=rho_liquid,
            vapor_density_kg_m3=rho_vapor,
            latent_heat_kj_kg=latent_heat,
        )

    except ThermodynamicsError:
        raise

    except Exception as exc:
        raise ThermodynamicCalculationError(
            f"Échec du calcul IAPWS à "
            f"{pressure} MPa absolus : {exc}"
        ) from exc


# ============================================================
# TEMPÉRATURE DE SATURATION
# ============================================================

def saturation_temperature(
    pressure_MPa_abs: float,
) -> float:
    """
    Retourne la température de saturation en °C.

    Paramètre
    ---------
    pressure_MPa_abs : float
        Pression absolue en MPa.

    Retour
    ------
    float
        Température de saturation en °C.
    """

    properties = saturation_properties_at_pressure(
        pressure_MPa_abs
    )

    return properties.temperature_C


# ============================================================
# CHALEUR LATENTE DE VAPORISATION
# ============================================================

def latent_heat_vaporization(
    pressure_MPa_abs: float,
) -> float:
    """
    Retourne la chaleur latente de vaporisation en kJ/kg.

    Définition :

        h_fg = h_vapeur saturée - h_liquide saturé
    """

    properties = saturation_properties_at_pressure(
        pressure_MPa_abs
    )

    return properties.latent_heat_kj_kg


# ============================================================
# TEST DIRECT DU MODULE
# ============================================================

def main() -> None:
    """Exemple de vérification du module thermodynamique."""

    pressure = 0.20

    properties = saturation_properties_at_pressure(pressure)

    print("=" * 60)
    print("PROPRIÉTÉS THERMODYNAMIQUES — IAPWS-IF97")
    print("=" * 60)

    print(f"Pression absolue        : {pressure:.4f} MPa")

    print(
        f"Température saturation : "
        f"{properties.temperature_C:.3f} °C"
    )

    print(
        f"Enthalpie liquide       : "
        f"{properties.liquid_enthalpy_kj_kg:.3f} kJ/kg"
    )

    print(
        f"Enthalpie vapeur        : "
        f"{properties.vapor_enthalpy_kj_kg:.3f} kJ/kg"
    )

    print(
        f"Chaleur latente         : "
        f"{properties.latent_heat_kj_kg:.3f} kJ/kg"
    )

    print(
        f"Masse volumique liquide : "
        f"{properties.liquid_density_kg_m3:.3f} kg/m3"
    )

    print(
        f"Masse volumique vapeur  : "
        f"{properties.vapor_density_kg_m3:.6f} kg/m3"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()
