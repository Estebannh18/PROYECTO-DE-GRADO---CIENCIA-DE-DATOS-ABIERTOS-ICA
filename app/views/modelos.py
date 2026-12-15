import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.estado import conjunto, resultados_experimento
from components.graficos import COLOR_VERSION, EJE_MM, HOVER_MM, MIL_MILLONES, ajustar
from components.ui import aviso_demo, encabezado, estado_vacio, pie_pagina, seccion, tarjeta_kpi

datos = conjunto()
metricas, pronosticos, efecto = resultados_experimento()

encabezado(
    "Modelos predictivos",
    "Los mismos modelos se entrenan con los datos en su estado original y con los datos curados, "
    "y se evalúan con validación temporal de origen móvil. La diferencia en el error responde la "
    "pregunta de investigación.",
    etiqueta="Experimento OE4",
)
if datos.es_demo:
    aviso_demo()

if metricas.empty or "MAPE" not in metricas:
    estado_vacio(
        "El experimento aún no se ha ejecutado",
        "Ejecute scripts/ejecutar_experimento.py para generar las métricas en reports/metricas.",
    )
    st.stop()

metricas = metricas.dropna(subset=["MAPE"])
# MAE y RMSE se expresan en miles de millones de pesos; MAPE en porcentaje.
metricas[["MAE", "RMSE"]] = metricas[["MAE", "RMSE"]] / MIL_MILLONES
pronosticos[["real", "pronostico"]] = pronosticos[["real", "pronostico"]] / MIL_MILLONES
metrica = st.segmented_control(
    "Métrica", ["MAPE", "MAE", "RMSE"], default="MAPE", label_visibility="collapsed"
)

mejor = metricas[metricas["version"] == "curada"].nsmallest(1, metrica).iloc[0]
c1, c2, c3 = st.columns(3)
with c1:
    unidad = " %" if metrica == "MAPE" else " mil M"
    valor = f"{mejor[metrica]:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    tarjeta_kpi("Mejor modelo (datos curados)", mejor["modelo"], f"{metrica} = {valor}{unidad}")
if not efecto.empty:
    with c2:
        promedio = efecto["mejora_relativa_%"].mean()
        tarjeta_kpi("Reducción media del MAPE", f"{promedio:.1f} %", "atribuible a la curaduría")
    with c3:
        mejoran = int((efecto["mejora"] > 0).sum())
        tarjeta_kpi("Modelos que mejoran", f"{mejoran} de {len(efecto)}", "al usar datos curados")

seccion(f"{metrica} por modelo y versión de los datos", "Menor es mejor.")
fig = px.bar(
    metricas,
    x="modelo",
    y=metrica,
    color="version",
    barmode="group",
    color_discrete_map=COLOR_VERSION,
    text_auto=".1f",
)
fig.update_traces(textposition="outside", cliponaxis=False)
fig.update_xaxes(title=None)
fig.update_yaxes(
    title="Porcentaje" if metrica == "MAPE" else EJE_MM,
    title_font=dict(size=12, color="#5B6675"),
    ticksuffix=" %" if metrica == "MAPE" else "",
)
st.plotly_chart(ajustar(fig, 380), use_container_width=True, config={"displayModeBar": False})

seccion(
    "Pronóstico frente a valor real",
    "Periodos de validación; cada punto se predijo sin ver el dato real.",
)
c1, c2 = st.columns([1, 3])
modelo = c1.selectbox("Modelo", metricas["modelo"].unique())
sel = pronosticos[pronosticos["modelo"] == modelo]
fig = go.Figure()
real = sel[sel["version"] == "curada"]
fig.add_scatter(
    x=real["fecha"],
    y=real["real"],
    name="Valor real verificado",
    mode="lines+markers",
    line=dict(color="#1C2430", width=2),
)
for version, color in COLOR_VERSION.items():
    s = sel[sel["version"] == version]
    fig.add_scatter(
        x=s["fecha"],
        y=s["pronostico"],
        name=f"Pronóstico ({version})",
        mode="lines+markers",
        line=dict(color=color, dash="dot" if version == "cruda" else "solid"),
    )
fig.update_traces(hovertemplate="%{x|%Y-%m}: " + HOVER_MM)
fig.update_yaxes(tickformat=",.0f", title=EJE_MM, title_font=dict(size=12, color="#5B6675"))
with c2:
    st.plotly_chart(ajustar(fig, 360), use_container_width=True, config={"displayModeBar": False})

with st.expander("Tabla completa de métricas"):
    st.dataframe(metricas.round(2), hide_index=True, use_container_width=True)

pie_pagina()
