"""Punto de entrada de la plataforma.  Ejecutar:  streamlit run app/main.py"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import streamlit as st  # noqa: E402

st.set_page_config(
    page_title="ICA · Datos abiertos",
    page_icon=":material/account_balance:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from components.ui import aplicar_estilo  # noqa: E402

aplicar_estilo()

VISTAS = Path(__file__).parent / "views"
navegacion = st.navigation(
    {
        "Conjunto de datos": [
            st.Page(
                VISTAS / "inicio.py", title="Panorama", icon=":material/dashboard:", default=True
            ),
            st.Page(
                VISTAS / "municipio.py",
                title="Consulta por municipio",
                icon=":material/location_city:",
            ),
            st.Page(VISTAS / "tarifas.py", title="Tarifas comparadas", icon=":material/compare:"),
            st.Page(
                VISTAS / "recaudo.py",
                title="Recaudo de Bucaramanga",
                icon=":material/monitoring:",
            ),
            st.Page(
                VISTAS / "datos.py", title="Descargas y diccionario", icon=":material/download:"
            ),
        ],
        "Curaduría": [
            st.Page(
                VISTAS / "calidad.py", title="Calidad y curaduría", icon=":material/fact_check:"
            ),
            st.Page(VISTAS / "asistente.py", title="Asistente normativo", icon=":material/forum:"),
        ],
        "Proyecto": [
            st.Page(VISTAS / "acerca.py", title="Metodología y metadatos", icon=":material/info:"),
        ],
    }
)

with st.sidebar:
    st.markdown(
        "**ICA · Datos abiertos**  \n"
        "<span style='color:#5B6675;font-size:.85rem'>Impuesto de Industria y Comercio en "
        "Colombia y recaudo de Bucaramanga</span>",
        unsafe_allow_html=True,
    )

navegacion.run()
