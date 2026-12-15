"""
gui/components.py
============================================================
BRIXIA - Reusable UI Components
============================================================

Composants réutilisables de l'interface Streamlit.
Design minimaliste : fond neutre, un seul accent, couleurs
d'état réservées aux messages et statuts (toujours avec symbole).
Tous les textes passent par utils.i18n.t().

Ce module assure uniquement la présentation des données.
Aucun calcul scientifique de procédé n'y est réalisé.
============================================================
"""

from __future__ import annotations

import html
import math
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from gui.theme_manager import get_current_theme_colors
from utils.helpers import (
    format_quantity,
    read_file_bytes,
    to_plain_dict,
)
from utils.i18n import t


# ============================================================
# 1. OUTILS INTERNES
# ============================================================

def _get_theme_colors() -> dict[str, Any]:
    return get_current_theme_colors()


def _safe_html(value: Any) -> str:
    """Convertit une valeur en texte HTML sécurisé."""
    return "—" if value is None else html.escape(str(value))


def _render_html(content: str) -> None:
    """Affiche du HTML interprété."""
    renderer = getattr(st, "html", None)
    if callable(renderer):
        renderer(content)
    else:
        st.markdown(content, unsafe_allow_html=True)


def _safe_number(value: Any) -> float | None:
    """Convertit une valeur numérique finie en float."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _convert_to_dataframe(data: Any) -> pd.DataFrame | None:
    """
    Convertit différentes structures en DataFrame.

    Formats : DataFrame, liste de dictionnaires, liste de listes,
    dictionnaire de colonnes ou de valeurs simples, tuple, None.
    """
    if data is None:
        return None

    if isinstance(data, pd.DataFrame):
        dataframe = data.copy()

    elif isinstance(data, dict):
        if not data:
            return None
        try:
            dataframe = pd.DataFrame(data)
        except (ValueError, TypeError):
            dataframe = pd.DataFrame([
                {t("common.parameter"): key, t("common.value"): str(value)}
                for key, value in data.items()
            ])

    elif isinstance(data, (list, tuple)):
        if len(data) == 0:
            return None
        try:
            dataframe = pd.DataFrame(data)
        except (ValueError, TypeError):
            return None

    else:
        raise TypeError(f"Format de données non pris en charge : {type(data).__name__}.")

    return None if dataframe.empty else dataframe


# ============================================================
# 2. TITRES
# ============================================================

def render_page_title(title: str, subtitle: str | None = None) -> None:
    """Titre principal de page : bandeau bleu nuit."""
    c = _get_theme_colors()

    subtitle_html = (
        f'<p style="margin:6px 0 0;color:{c["sidebar_muted"]};font-size:14px;line-height:1.5;">'
        f"{_safe_html(subtitle)}</p>"
        if subtitle
        else ""
    )

    _render_html(
        f'<div style="background:{c["secondary"]};border-left:4px solid {c["accent"]};'
        f'border-radius:8px;padding:20px 24px;margin-bottom:22px;">'
        f'<h1 style="margin:0;color:{c["sidebar_text"]};font-size:26px;font-weight:650;'
        f'line-height:1.25;">{_safe_html(title)}</h1>{subtitle_html}</div>'
    )


def render_section_title(title: str, description: str | None = None) -> None:
    """Titre de section avec repère d'accent."""
    c = _get_theme_colors()

    description_html = (
        f'<p style="margin:3px 0 0 14px;color:{c["muted_text"]};font-size:13px;line-height:1.5;">'
        f"{_safe_html(description)}</p>"
        if description
        else ""
    )

    _render_html(
        f'<div style="margin:22px 0 10px;">'
        f'<h2 style="margin:0;color:{c["secondary"]};font-size:17px;font-weight:650;'
        f'display:flex;align-items:center;gap:10px;">'
        f'<span aria-hidden="true" style="width:4px;height:18px;border-radius:2px;'
        f'background:{c["accent"]};display:inline-block;"></span>'
        f"{_safe_html(title)}</h2>{description_html}</div>"
    )


def render_divider() -> None:
    """Séparateur horizontal."""
    st.divider()


# ============================================================
# 3. INDICATEURS (KPI)
# ============================================================

def render_kpi(
    label: str,
    value: Any,
    delta: str | None = None,
    help_text: str | None = None,
) -> None:
    """Indicateur de performance (st.metric, style du thème)."""
    st.metric(
        label=str(label) if label else " ",
        value="—" if value is None else str(value),
        delta=delta,
        delta_color="off",
        help=help_text,
    )


def render_kpi_row(metrics: list[dict[str, Any]]) -> None:
    """Plusieurs indicateurs sur une même ligne."""
    metrics = [m for m in (metrics or []) if isinstance(m, dict)]
    if not metrics:
        return

    for column, metric in zip(st.columns(len(metrics), gap="medium"), metrics):
        with column:
            render_kpi(
                label=metric.get("label", ""),
                value=metric.get("value", "—"),
                delta=metric.get("delta"),
                help_text=metric.get("help"),
            )


def render_mass_balance_kpis(result: Any) -> None:
    """Indicateurs de bilan massique disponibles."""
    data = to_plain_dict(result)

    if not isinstance(data, dict):
        st.info(t("components.mass.none"))
        return

    feed = data.get("feed", {})
    evaporator = data.get("evaporator", {})
    metrics = []

    if isinstance(feed, dict) and "total_mass_flow_kg_h" in feed:
        metrics.append({
            "label": t("metric.feed_flow"),
            "value": format_quantity(feed["total_mass_flow_kg_h"], "kg/h"),
        })

    if isinstance(evaporator, dict):
        if "evaporated_water_kg_h" in evaporator:
            metrics.append({
                "label": t("metric.evaporated_water"),
                "value": format_quantity(evaporator["evaporated_water_kg_h"], "kg/h"),
            })
        if "syrup_flow_kg_h" in evaporator:
            metrics.append({
                "label": t("metric.syrup_flow"),
                "value": format_quantity(evaporator["syrup_flow_kg_h"], "kg/h"),
            })

    if metrics:
        render_kpi_row(metrics)
    else:
        st.info(t("components.mass.unavailable"))


# ============================================================
# 4. MESSAGES ET STATUTS
# ============================================================

# type -> (couleur du thème, symbole, rôle ARIA)
_MESSAGE_STYLES = {
    "success": ("success", "✓", "status"),
    "error": ("error", "✕", "alert"),
    "warning": ("warning", "!", "alert"),
    "info": ("accent", "i", "status"),
}

# statut normalisé -> (clé de traduction, couleur du thème)
_STATUS_STYLES = {
    "SUCCESS": ("status.success", "success"),
    "COMPLETED": ("status.success", "success"),
    "CONVERGED": ("status.converged", "success"),
    "ERROR": ("status.error", "error"),
    "FAILED": ("status.failed", "error"),
    "RUNNING": ("status.running", "warning"),
    "NOT_RUN": ("status.not_run", "muted_text"),
    "PENDING": ("status.not_run", "muted_text"),
    "OK": ("status.ok", "success"),
    "WARNING": ("status.warning", "warning"),
}


def _render_message(message: str, message_type: str) -> None:
    c = _get_theme_colors()
    color_key, icon, role = _MESSAGE_STYLES[message_type]
    color = c[color_key]

    _render_html(
        f'<div role="{role}" style="display:flex;align-items:flex-start;gap:10px;'
        f'background:{c["surface"]};border:1px solid {c["border"]};'
        f'border-left:4px solid {color};border-radius:6px;padding:10px 14px;margin:6px 0;">'
        f'<span aria-hidden="true" style="color:{color};font-weight:800;'
        f'width:16px;text-align:center;flex-shrink:0;">{icon}</span>'
        f'<span style="color:{c["text"]};font-size:14px;line-height:1.5;">'
        f"{_safe_html(message)}</span></div>"
    )


def render_success(message: str) -> None:
    _render_message(str(message), "success")


def render_error(message: str) -> None:
    _render_message(str(message), "error")


def render_warning(message: str) -> None:
    _render_message(str(message), "warning")


def render_info(message: str) -> None:
    _render_message(str(message), "info")


def _status_style(status: Any) -> tuple[str, str]:
    """Libellé traduit et couleur du thème pour un statut."""
    c = _get_theme_colors()

    if isinstance(status, bool):
        normalized = "SUCCESS" if status else "ERROR"
    else:
        normalized = str(status).strip().upper().replace(" ", "_")

    label_key, color_name = _STATUS_STYLES.get(normalized, ("status.unknown", "muted_text"))
    return t(label_key), c[color_name]


def render_status(status: Any, details: str | None = None) -> None:
    """Statut avec libellé, pastille de couleur et détail facultatif."""
    c = _get_theme_colors()
    label, color = _status_style(status)

    details_html = (
        f'<div style="color:{c["muted_text"]};font-size:12px;margin-top:4px;">'
        f"{_safe_html(details)}</div>"
        if details
        else ""
    )

    _render_html(
        f'<div style="display:inline-flex;flex-direction:column;padding:8px 12px;'
        f'border:1px solid {c["border"]};border-radius:6px;background:{c["surface"]};">'
        f'<div style="display:flex;align-items:center;gap:8px;color:{color};'
        f'font-size:13px;font-weight:650;">'
        f'<span aria-hidden="true" style="width:8px;height:8px;background:{color};'
        f'border-radius:50%;display:inline-block;"></span>{_safe_html(label)}</div>'
        f"{details_html}</div>"
    )


def render_validation_errors(errors: list[str]) -> None:
    """Erreurs de validation des paramètres."""
    if not errors:
        render_success(t("components.validation.ok"))
        return

    render_error(t("components.validation.errors"))

    c = _get_theme_colors()
    for error in errors:
        _render_html(
            f'<div style="padding:6px 10px;margin:4px 0;border-left:3px solid {c["error"]};'
            f'background:{c["surface"]};border-radius:4px;color:{c["text"]};font-size:13px;">'
            f"{_safe_html(error)}</div>"
        )


# ============================================================
# 5. NOTIFICATIONS
# ============================================================

NOTIFICATIONS_KEY = "notifications"
MAX_NOTIFICATIONS = 50

_TOAST_ICONS = {
    "success": ":material/check_circle:",
    "error": ":material/error:",
    "warning": ":material/warning:",
    "info": ":material/info:",
}

_LEVEL_RENDERERS = {
    "success": render_success,
    "error": render_error,
    "warning": render_warning,
    "info": render_info,
}


def notify(key: str, level: str = "info", toast: bool = False, **params: Any) -> None:
    """
    Enregistre une notification.

    On conserve la clé de traduction et ses paramètres, pas le texte :
    un changement de langue traduit donc aussi les notifications déjà reçues.
    """
    if level not in _LEVEL_RENDERERS:
        level = "info"

    items = st.session_state.get(NOTIFICATIONS_KEY)
    if not isinstance(items, list):
        items = []

    items.append({
        "key": key,
        "params": params,
        "level": level,
        "time": datetime.now().strftime("%d/%m/%Y %H:%M"),
    })

    st.session_state[NOTIFICATIONS_KEY] = items[-MAX_NOTIFICATIONS:]

    if toast:
        st.toast(t(key, **params), icon=_TOAST_ICONS[level])


def render_notifications(limit: int = 5) -> None:
    """Affiche les dernières notifications (si l'option est activée)."""
    if not st.session_state.get("show_notifications", True):
        return

    items = st.session_state.get(NOTIFICATIONS_KEY)
    if not isinstance(items, list) or not items:
        render_info(t("components.notifications.empty"))
        return

    for item in reversed(items[-max(1, int(limit)):]):
        if isinstance(item, str):
            render_info(item)
            continue
        if not isinstance(item, dict):
            continue

        render_message = _LEVEL_RENDERERS.get(item.get("level"), render_info)
        render_message(t(str(item.get("key", "")), **(item.get("params") or {})))
        st.caption(str(item.get("time", "")))


# ============================================================
# 6. TABLEAUX
# ============================================================

def render_dataframe(
    dataframe: Any,
    height: int | str | None = None,
    use_container_width: bool = True,
) -> None:
    """
    Affiche un tableau.

    height : None (automatique), entier positif (pixels),
    "stretch" ou "content".
    """
    try:
        df = _convert_to_dataframe(dataframe)
    except (TypeError, ValueError):
        render_error(t("components.table.error"))
        return

    if df is None:
        render_info(t("components.table.empty"))
        return

    kwargs: dict[str, Any] = {"hide_index": True}

    if isinstance(height, int) and not isinstance(height, bool) and height > 0:
        kwargs["height"] = height
    elif height in ("stretch", "content"):
        kwargs["height"] = height

    try:
        st.dataframe(df, width="stretch" if use_container_width else "content", **kwargs)
    except TypeError:
        # Anciennes versions de Streamlit : pas de paramètre width,
        # et hauteur uniquement en pixels.
        if isinstance(kwargs.get("height"), str):
            del kwargs["height"]
        st.dataframe(df, use_container_width=use_container_width, **kwargs)


def render_dict_table(
    data: dict[str, Any],
    key_column: str | None = None,
    value_column: str | None = None,
) -> None:
    """Affiche un dictionnaire sous forme de tableau."""
    if not isinstance(data, dict) or not data:
        render_info(t("components.dict.empty"))
        return

    key_column = key_column or t("common.parameter")
    value_column = value_column or t("common.value")

    render_dataframe(
        pd.DataFrame([{key_column: key, value_column: str(value)} for key, value in data.items()])
    )


# ============================================================
# 7. RÉSULTATS
# ============================================================

def render_result_json(
    result: Any,
    expanded: bool = False,
    label: str | None = None,
) -> None:
    """
    Structure complète d'un résultat, pour le diagnostic uniquement.

    Non utilisée par les pages BRIXIA : le JSON brut n'est pas
    présenté aux utilisateurs.
    """
    with st.expander(label or t("components.json.label"), expanded=expanded):
        st.json(to_plain_dict(result), expanded=expanded)


def _build_metric_if_present(source: dict, key: str, label: str, unit: str) -> dict | None:
    """Construit un indicateur uniquement si sa donnée existe."""
    value = source.get(key)
    if value is None:
        return None
    return {"label": label, "value": format_quantity(value, unit)}


def _render_metric_section(source: Any, definitions: list[tuple[str, str, str]]) -> None:
    """definitions : (clé de donnée, clé de traduction du libellé, unité)."""
    if not isinstance(source, dict):
        return
    metrics = [
        metric
        for key, label_key, unit in definitions
        if (metric := _build_metric_if_present(source, key, t(label_key), unit))
    ]
    if metrics:
        render_kpi_row(metrics)


def render_simulation_summary(result: Any) -> None:
    """Résumé des résultats du cas de base (sans JSON brut)."""
    data = to_plain_dict(result)

    if not isinstance(data, dict):
        render_warning(t("components.summary.invalid"))
        return

    render_section_title(t("components.summary.title"), t("components.summary.description"))

    _render_metric_section(data.get("feed"), [
        ("total_mass_flow_kg_h", "metric.feed_total", "kg/h"),
        ("sucrose_flow_kg_h", "metric.sucrose_in", "kg/h"),
        ("water_flow_kg_h", "metric.water_in", "kg/h"),
    ])

    if isinstance(data.get("evaporator"), dict):
        render_section_title(t("section.evaporation"))
        _render_metric_section(data["evaporator"], [
            ("evaporated_water_kg_h", "metric.evaporated_water", "kg/h"),
            ("syrup_flow_kg_h", "metric.syrup_flow", "kg/h"),
            ("thermal_duty_kW", "metric.thermal_duty", "kW"),
        ])

    if isinstance(data.get("crystallizer"), dict):
        render_section_title(t("section.crystallization"))
        _render_metric_section(data["crystallizer"], [
            ("crystal_mass_kg_h", "metric.crystal_mass", "kg/h"),
            ("net_crystal_growth_kg_h", "metric.net_growth", "kg/h"),
            ("mother_liquor_mass_kg_h", "metric.mother_liquor", "kg/h"),
        ])


# ============================================================
# 8. TÉLÉCHARGEMENT
# ============================================================

_MIME_TYPES = {
    ".csv": "text/csv",
    ".json": "application/json",
    ".txt": "text/plain",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".pdf": "application/pdf",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def render_download_button(
    filepath: str | Path,
    label: str | None = None,
    mime: str | None = None,
    key: str | None = None,
) -> None:
    """Bouton de téléchargement pour un fichier."""
    path = Path(filepath)

    if not path.is_file():
        render_warning(t("components.download.unavailable", name=path.name))
        return

    try:
        file_data = read_file_bytes(path)
    except Exception:
        render_error(t("components.download.read_error", name=path.name))
        return

    st.download_button(
        label=label or t("components.download.label", name=path.name),
        data=file_data,
        file_name=path.name,
        mime=mime or _MIME_TYPES.get(path.suffix.lower(), "application/octet-stream"),
        key=key,
    )


def render_download_dataframe(
    dataframe: Any,
    filename: str = "resultats.csv",
    label: str | None = None,
    key: str | None = None,
) -> None:
    """Téléchargement d'un tableau au format CSV."""
    try:
        df = _convert_to_dataframe(dataframe)
    except (TypeError, ValueError):
        render_error(t("components.csv.error"))
        return

    if df is None:
        render_info(t("components.csv.empty"))
        return

    st.download_button(
        label=label or t("components.csv.label"),
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=key,
    )


# ============================================================
# 9. PROGRESSION
# ============================================================

def render_progress(current: int, total: int, label: str | None = None) -> None:
    """Progression numérique sécurisée."""
    total_value = _safe_number(total)
    current_value = _safe_number(current) or 0.0

    if total_value is None or total_value <= 0:
        render_info(t("components.progress.empty"))
        return

    st.progress(
        max(0.0, min(current_value / total_value, 1.0)),
        text=f"{label or t('components.progress.label')} : {current_value:g} / {total_value:g}",
    )


# ============================================================
# 10. INFORMATIONS
# ============================================================

def get_component_theme_information() -> dict:
    """Informations sur le thème utilisé par les composants."""
    return {"theme_colors": _get_theme_colors(), "theme_aware": True}