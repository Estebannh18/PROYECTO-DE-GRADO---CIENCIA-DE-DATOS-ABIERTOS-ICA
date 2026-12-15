"""Punto de entrada de la plataforma.  Ejecutar:  streamlit run app/main.py"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import streamlit as st  # noqa: E402

st.set_page_config(
    page_title="ICA Bucaramanga · Datos abiertos",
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
                VISTAS / "explorar.py", title="Consulta y descarga", icon=":material/table_view:"
            ),
            st.Page(VISTAS / "analisis.py", title="Análisis", icon=":material/monitoring:"),
            st.Page(VISTAS / "calidad.py", title="Calidad de datos", icon=":material/fact_check:"),
        ],
        "Investigación": [
            st.Page(
                VISTAS / "modelos.py", title="Modelos predictivos", icon=":material/model_training:"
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
        "**ICA Bucaramanga**  \n"
        "<span style='color:#5B6675;font-size:.85rem'>Datos abiertos del Impuesto de Industria y Comercio</span>",
        unsafe_allow_html=True,
    )

navegacion.run()
