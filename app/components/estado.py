"""Acceso a datos con caché, compartido entre vistas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ica.config import DIR_METRICAS
from ica.datos.carga import Conjunto, cargar_conjunto


@st.cache_data(ttl=3600, show_spinner=False)
def conjunto() -> Conjunto:
    return cargar_conjunto()


@st.cache_data(ttl=3600, show_spinner=False)
def resultados_experimento() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    def leer(nombre: str) -> pd.DataFrame:
        ruta = DIR_METRICAS / f"{nombre}.csv"
        return pd.read_csv(ruta) if ruta.exists() else pd.DataFrame()

    pron = leer("pronosticos")
    if not pron.empty:
        pron["fecha"] = pd.to_datetime(pron["fecha"])
    return leer("metricas"), pron, leer("efecto")


def recaudo_anual(recaudo: pd.DataFrame, fuente: str = "hacienda") -> pd.DataFrame:
    """Recaudo total por año, marcando si el año tiene todos sus periodos reportados."""
    df = recaudo[recaudo["fuente"] == fuente] if "fuente" in recaudo else recaudo
    valores = [c for c in ("valor_corriente_cop", "valor_constante_cop") if c in df]
    anual = df.groupby("anio", as_index=False)[valores].sum()
    periodos = df.groupby("anio")["fecha"].nunique()
    anual["completo"] = anual["anio"].map(periodos).eq(periodos.mode().iat[0]).to_numpy()
    return anual
