"""
gui/navigation.py
============================================================
BRIXIA - Navigation entre les pages
============================================================
Les pages étant déclarées avec st.Page(fonction), st.switch_page
exige l'objet Page et non un chemin de fichier. app.py enregistre
les pages ici à chaque exécution ; les autres modules appellent
go_to("Simulation"), go_to("Résultats"), etc.
============================================================
"""

from __future__ import annotations

import streamlit as st
from streamlit.errors import StreamlitAPIException

PAGES_STATE_KEY = "_brixia_page_objects"

_UNAVAILABLE_MESSAGE = "La navigation automatique n'est pas disponible. Utilisez le menu latéral."


def register_pages(pages: dict) -> None:
    """Enregistre les objets st.Page par nom de page."""
    st.session_state[PAGES_STATE_KEY] = dict(pages)


def get_page(page_name: str):
    """Retourne l'objet st.Page enregistré, ou None."""
    return st.session_state.get(PAGES_STATE_KEY, {}).get(page_name)


def available_pages() -> list[str]:
    """Noms des pages enregistrées."""
    return list(st.session_state.get(PAGES_STATE_KEY, {}))


def go_to(page_name: str) -> bool:
    """
    Navigue vers une page par son nom.

    Retourne False si la page est inconnue ou si la navigation échoue.
    Les exceptions internes de Streamlit servant à relancer le script
    (StopException / RerunException) ne sont volontairement pas
    interceptées : seule StreamlitAPIException l'est.
    """
    page = get_page(page_name)

    if page is None:
        st.warning(f"Page « {page_name} » introuvable. {_UNAVAILABLE_MESSAGE}")
        return False

    try:
        st.switch_page(page)
    except StreamlitAPIException:
        st.warning(_UNAVAILABLE_MESSAGE)
        return False

    return True