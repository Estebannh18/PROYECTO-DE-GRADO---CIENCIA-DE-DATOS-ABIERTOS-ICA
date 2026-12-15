"""Plantilla visual única para todos los gráficos Plotly de la plataforma."""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

PALETA = ["#0F6E6E", "#3F4C9A", "#B4532A", "#9A6A12", "#5B6675", "#2F855A"]
COLOR_FUENTE = {"hacienda": "#0F6E6E", "chip": "#8A94A3"}
COLOR_VERSION = {"cruda": "#B4532A", "curada": "#0F6E6E"}
COLOR_SECTOR = {
    "industrial": "#3F4C9A",
    "comercial": "#0F6E6E",
    "servicios": "#B4532A",
    "financiero": "#9A6A12",
}

pio.templates["ica"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family="Inter, system-ui, sans-serif", size=13, color="#1C2430"),
        colorway=PALETA,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=36, b=8),
        title=dict(font=dict(size=14, color="#1C2430"), x=0, xanchor="left"),
        xaxis=dict(showgrid=False, linecolor="#C9D0D8", ticks="outside", tickcolor="#C9D0D8"),
        yaxis=dict(gridcolor="#EDF0F3", zeroline=False, linecolor="rgba(0,0,0,0)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title_text=""),
        hoverlabel=dict(bgcolor="white", bordercolor="#C9D0D8", font=dict(family="Inter", size=12)),
        separators=",.",
    )
)
pio.templates.default = "ica"


def ajustar(fig: go.Figure, alto: int = 380) -> go.Figure:
    fig.update_layout(height=alto)
    return fig


# Las cifras en pesos se grafican en miles de millones: es la unidad habitual de los
# informes de Hacienda y evita sufijos del SI (G, T) poco legibles en español.
MIL_MILLONES = 1e9
EJE_MM = "Miles de millones de pesos"
HOVER_MM = "$ %{y:,.1f} mil M"
