import plotly.express as px
import streamlit as st

from components.estado import conjunto
from components.graficos import COLOR_FUENTE, COLOR_SECTOR, EJE_MM, HOVER_MM, MIL_MILLONES, ajustar
from components.ui import aviso_demo, encabezado, estado_vacio, pie_pagina, seccion

datos = conjunto()

encabezado(
    "Análisis",
    "Visualizaciones comparativas del recaudo por periodo, concepto y fuente, y de la evolución "
    "de las tarifas por actividad económica.",
    etiqueta="Visualización",
)
if datos.es_demo:
    aviso_demo()
if not datos.disponible:
    estado_vacio("Sin datos publicados", "No hay información para analizar.")
    st.stop()

r = datos.recaudo
valor = st.segmented_control(
    "Unidad",
    ["Pesos corrientes", "Pesos constantes"],
    default="Pesos corrientes",
    label_visibility="collapsed",
)
col_valor = (
    "valor_constante_cop"
    if valor == "Pesos constantes" and "valor_constante_cop" in r
    else "valor_corriente_cop"
)

# Cifras en miles de millones de pesos para todos los gráficos de recaudo.
r = r.assign(**{col_valor: r[col_valor] / MIL_MILLONES})

seccion(
    "Serie de recaudo por periodo", "Total de conceptos ICA, comparando las dos fuentes oficiales."
)
serie = r.groupby(["fecha", "fuente"], as_index=False)[col_valor].sum()
fig = px.line(serie, x="fecha", y=col_valor, color="fuente", color_discrete_map=COLOR_FUENTE)
fig.update_traces(hovertemplate="%{x|%Y-%m}: " + HOVER_MM)
fig.update_yaxes(tickformat=",.0f", title=EJE_MM, title_font=dict(size=12, color="#5B6675"))
fig.update_xaxes(title=None, rangeslider_visible=False)
st.plotly_chart(ajustar(fig, 380), use_container_width=True, config={"displayModeBar": False})

c1, c2 = st.columns(2)
with c1:
    seccion("Estacionalidad", "Recaudo promedio por trimestre (Hacienda).")
    h = r[r["fuente"] == "hacienda"].assign(
        trimestre=lambda d: "T" + d["fecha"].dt.quarter.astype(str)
    )
    est = h.groupby(["anio", "trimestre"], as_index=False)[col_valor].sum()
    fig = px.box(
        est, x="trimestre", y=col_valor, category_orders={"trimestre": ["T1", "T2", "T3", "T4"]}
    )
    fig.update_traces(marker_color="#0F6E6E")
    fig.update_yaxes(tickformat=",.0f", title=EJE_MM, title_font=dict(size=12, color="#5B6675"))
    fig.update_xaxes(title=None)
    st.plotly_chart(ajustar(fig, 320), use_container_width=True, config={"displayModeBar": False})

with c2:
    seccion("Concepto de ingreso", "Participación anual de cada concepto (Hacienda).")
    comp = h.groupby(["anio", "concepto"], as_index=False)[col_valor].sum()
    fig = px.area(comp, x="anio", y=col_valor, color="concepto", groupnorm="percent")
    fig.update_yaxes(ticksuffix=" %", title=None)
    fig.update_xaxes(title=None)
    st.plotly_chart(ajustar(fig, 320), use_container_width=True, config={"displayModeBar": False})

if not datos.tarifas.empty:
    seccion("Evolución de tarifas", "Tarifa por mil de cada actividad según la norma vigente.")
    t = datos.tarifas
    actividades = st.multiselect(
        "Actividades",
        sorted(t["descripcion_actividad"].unique()),
        default=sorted(t["descripcion_actividad"].unique())[:4],
    )
    sel = t[t["descripcion_actividad"].isin(actividades)].copy()
    sel["vigencia_fin"] = sel["vigencia_fin"].fillna(r["anio"].max())
    fig = px.timeline(
        sel.assign(
            desde=sel["vigencia_inicio"].astype(int).astype(str) + "-01-01",
            hasta=(sel["vigencia_fin"].astype(int) + 1).astype(str) + "-01-01",
        ),
        x_start="desde",
        x_end="hasta",
        y="descripcion_actividad",
        color="sector",
        text="tarifa_por_mil",
        color_discrete_map=COLOR_SECTOR,
    )
    fig.update_traces(texttemplate="%{text:.1f} ‰", textposition="inside")
    fig.update_yaxes(title=None, autorange="reversed")
    fig.update_xaxes(title=None)
    st.plotly_chart(
        ajustar(fig, 120 + 48 * max(len(actividades), 1)),
        use_container_width=True,
        config={"displayModeBar": False},
    )

pie_pagina()
