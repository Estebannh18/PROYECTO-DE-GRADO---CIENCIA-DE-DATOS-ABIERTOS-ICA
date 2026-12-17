"""Acceso a datos con caché, compartido entre vistas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ica.datos.publicado import (
    Normativo,
    Recaudo,
    cargar_normativo,
    cargar_recaudo,
    catalogo_archivos,
)


@st.cache_data(ttl=3600, show_spinner="Cargando el conjunto normativo…")
def normativo() -> Normativo:
    return cargar_normativo()


@st.cache_data(ttl=3600, show_spinner=False)
def recaudo() -> Recaudo:
    return cargar_recaudo()


@st.cache_data(ttl=3600, show_spinner=False)
def catalogo() -> pd.DataFrame:
    return catalogo_archivos()


@st.cache_data(show_spinner=False)
def csv_bytes(df: pd.DataFrame) -> bytes:
    """CSV en UTF-8 con BOM para que Excel muestre bien las tildes."""
    return df.to_csv(index=False).encode("utf-8-sig")


@st.cache_data(ttl=3600, show_spinner=False)
def reportes_calidad() -> dict[str, pd.DataFrame]:
    from ica.datos.publicado import cargar_reportes_calidad

    return cargar_reportes_calidad()


@st.cache_data(ttl=3600, show_spinner=False)
def experimento() -> dict[str, pd.DataFrame]:
    from ica.datos.publicado import cargar_experimento

    return cargar_experimento()
