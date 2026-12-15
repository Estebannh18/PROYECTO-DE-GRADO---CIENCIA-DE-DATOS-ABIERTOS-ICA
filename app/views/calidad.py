import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.estado import conjunto
from components.graficos import COLOR_VERSION, ajustar
from components.ui import aviso_demo, encabezado, estado_vacio, pie_pagina, seccion
from ica.curaduria.calidad import diferencias_entre_fuentes, perfil_calidad
from ica.datos.esquema import RECAUDO, TARIFAS, validar

datos = conjunto()

encabezado(
    "Calidad de datos",
    "Diagnóstico según las dimensiones de Wang y Strong (1996): completitud, exactitud, "
    "consistencia y actualidad. Compara la información tal como llega de las fuentes con el "
    "conjunto curado.",
    etiqueta="Curaduría",
)
if datos.es_demo:
    aviso_demo()
if not datos.disponible:
    estado_vacio("Sin datos publicados", "No hay información para evaluar.")
    st.stop()

curado = perfil_calidad(datos.recaudo, RECAUDO)
versiones = {"curada": curado}
if datos.recaudo_crudo is not None:
    crudo = datos.recaudo_crudo.copy()
    crudo["valor_corriente_cop"] = pd.to_numeric(crudo["valor_corriente_cop"], errors="coerce")
    versiones = {"cruda": perfil_calidad(crudo, RECAUDO), **versiones}

seccion("Perfil de calidad del recaudo", "Puntaje entre 0 y 1 por dimensión.")
c1, c2 = st.columns([1.3, 1])
with c1:
    fig = go.Figure()
    for version, perfil in versiones.items():
        dims = list(perfil)
        fig.add_scatterpolar(
            r=[*perfil.values(), list(perfil.values())[0]],
            theta=[*dims, dims[0]],
            name=version.capitalize(),
            fill="toself",
            opacity=0.75,
            line=dict(color=COLOR_VERSION[version], width=2),
        )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(range=[0, 1], tickformat=".0%", gridcolor="#E3E7EC"),
            angularaxis=dict(gridcolor="#E3E7EC"),
            bgcolor="rgba(0,0,0,0)",
        )
    )
    st.plotly_chart(ajustar(fig, 360), use_container_width=True, config={"displayModeBar": False})
with c2:
    tabla = pd.DataFrame(versiones).rename_axis("Dimensión").reset_index()
    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True,
        column_config={
            v: st.column_config.ProgressColumn(
                v.capitalize(), min_value=0, max_value=1, format="%.2f"
            )
            for v in versiones
        },
    )

seccion("Hallazgos de validación", "Reglas del esquema que no se cumplen, por tabla y campo.")
hallazgos = [validar(datos.recaudo, RECAUDO), validar(datos.tarifas, TARIFAS)]
if datos.recaudo_crudo is not None:
    hallazgos.insert(0, validar(datos.recaudo_crudo, RECAUDO).assign(tabla="recaudo (crudo)"))
hallazgos = pd.concat(hallazgos, ignore_index=True)
if hallazgos.empty:
    st.success("El conjunto curado cumple todas las reglas del esquema.")
else:
    st.dataframe(hallazgos, hide_index=True, use_container_width=True)

seccion("Consistencia entre fuentes", "Periodos donde Hacienda y CHIP difieren más de 1 %.")
dif = diferencias_entre_fuentes(datos.recaudo)
if dif.empty:
    st.caption("No se encontraron diferencias superiores al umbral.")
else:
    dif["diferencia_relativa"] *= 100
    st.dataframe(
        dif,
        hide_index=True,
        use_container_width=True,
        column_config={
            "diferencia_relativa": st.column_config.NumberColumn("Diferencia", format="%.2f%%")
        },
    )

pie_pagina()
