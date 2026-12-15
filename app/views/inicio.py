import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.estado import conjunto, recaudo_anual
from components.graficos import COLOR_SECTOR, EJE_MM, HOVER_MM, MIL_MILLONES, ajustar
from components.ui import (
    aviso_demo,
    encabezado,
    estado_vacio,
    pesos,
    pie_pagina,
    seccion,
    tarjeta_kpi,
)

datos = conjunto()

encabezado(
    "Impuesto de Industria y Comercio en Bucaramanga",
    "Conjunto de datos abierto, curado y documentado sobre las tarifas y el recaudo del ICA, "
    "con herramientas de consulta, análisis y pronóstico.",
    etiqueta="Panorama",
)

if datos.es_demo:
    aviso_demo()

if not datos.disponible:
    estado_vacio(
        "Aún no hay datos publicados",
        "Ejecute el pipeline de curaduría o genere los datos de demostración con "
        "scripts/generar_datos_demo.py.",
    )
    st.stop()

recaudo = datos.recaudo
anual = recaudo_anual(recaudo)
completos = anual[anual["completo"]]
ultimo = completos.iloc[-1]
previo = completos.iloc[-2] if len(completos) > 1 else None
variacion = (
    (ultimo.valor_corriente_cop / previo.valor_corriente_cop - 1) * 100
    if previo is not None
    else None
)

vigentes = (
    datos.tarifas[datos.tarifas["vigencia_fin"].isna()]
    if not datos.tarifas.empty
    else datos.tarifas
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    tarjeta_kpi(
        f"Recaudo {int(ultimo.anio)}",
        pesos(ultimo.valor_corriente_cop),
        "frente al año anterior",
        variacion,
    )
with c2:
    serie_anios = f"{int(anual.anio.min())}–{int(anual.anio.max())}"
    tarjeta_kpi(
        "Cobertura temporal", serie_anios, f"{recaudo['fecha'].nunique()} periodos reportados"
    )
with c3:
    tarjeta_kpi(
        "Actividades con tarifa vigente",
        f"{len(vigentes)}",
        f"{datos.acuerdos.shape[0]} normas compiladas",
    )
with c4:
    promedio = vigentes["tarifa_por_mil"].mean() if len(vigentes) else None
    tarjeta_kpi(
        "Tarifa promedio vigente",
        f"{promedio:.1f} ‰" if promedio else "—",
        "por mil sobre ingresos brutos",
    )

seccion(
    "Evolución del recaudo",
    "Recaudo anual en pesos corrientes y constantes (Secretaría de Hacienda).",
)
fig = go.Figure()
fig.add_bar(
    x=anual["anio"],
    y=anual["valor_corriente_cop"] / MIL_MILLONES,
    name="Pesos corrientes",
    marker_color=["#0F6E6E" if c else "#A9CFCC" for c in anual["completo"]],
    hovertemplate="%{x}: " + HOVER_MM + "<extra>Corrientes</extra>",
)
if "valor_constante_cop" in anual:
    fig.add_scatter(
        x=anual["anio"],
        y=anual["valor_constante_cop"] / MIL_MILLONES,
        name="Pesos constantes",
        mode="lines+markers",
        line=dict(color="#1C2430", width=2),
        marker=dict(size=5),
        hovertemplate="%{x}: " + HOVER_MM + "<extra>Constantes</extra>",
    )
fig.update_yaxes(tickformat=",.0f", title=EJE_MM, title_font=dict(size=12, color="#5B6675"))
fig.update_xaxes(dtick=2, title=None)
st.plotly_chart(ajustar(fig, 400), use_container_width=True, config={"displayModeBar": False})

col_a, col_b = st.columns([1.1, 1])
with col_a:
    seccion("Composición del recaudo", f"Participación por concepto, {int(ultimo.anio)}.")
    ult = recaudo[(recaudo["anio"] == ultimo.anio) & (recaudo["fuente"] == "hacienda")]
    comp = (
        ult.groupby("concepto", as_index=False)["valor_corriente_cop"]
        .sum()
        .sort_values("valor_corriente_cop")
    )
    comp["mm"] = comp["valor_corriente_cop"] / MIL_MILLONES
    fig = px.bar(comp, x="mm", y="concepto", orientation="h")
    fig.update_traces(
        marker_color="#0F6E6E",
        texttemplate="$ %{x:,.1f} mil M",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}: $ %{x:,.1f} mil M<extra></extra>",
    )
    fig.update_xaxes(visible=False, range=[0, comp["mm"].max() * 1.35])
    fig.update_yaxes(title=None)
    st.plotly_chart(ajustar(fig, 260), use_container_width=True, config={"displayModeBar": False})

with col_b:
    seccion("Tarifas vigentes por sector", "Distribución de la tarifa por mil.")
    if len(vigentes):
        fig = px.box(
            vigentes,
            x="sector",
            y="tarifa_por_mil",
            color="sector",
            points="all",
            color_discrete_map=COLOR_SECTOR,
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="‰")
        fig.update_xaxes(title=None)
        st.plotly_chart(
            ajustar(fig, 260), use_container_width=True, config={"displayModeBar": False}
        )
    else:
        estado_vacio("Sin tarifas", "El conjunto aún no incluye tarifas.")

pie_pagina()
