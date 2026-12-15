"""Componentes visuales compartidos por todas las vistas de la plataforma."""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

_CSS = (Path(__file__).resolve().parents[1] / "assets" / "estilo.css").read_text(encoding="utf-8")


def aplicar_estilo() -> None:
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)


def encabezado(titulo: str, descripcion: str, etiqueta: str | None = None) -> None:
    chip = f'<span class="enc-etiqueta">{escape(etiqueta)}</span>' if etiqueta else ""
    st.markdown(
        f"""<div class="enc">
              {chip}
              <h1>{escape(titulo)}</h1>
              <p>{escape(descripcion)}</p>
            </div>""",
        unsafe_allow_html=True,
    )


def tarjeta_kpi(
    etiqueta: str, valor: str, detalle: str = "", tendencia: float | None = None
) -> None:
    clase, signo = "", ""
    if tendencia is not None:
        clase = "sube" if tendencia >= 0 else "baja"
        signo = f'<span class="kpi-tend {clase}">{"+" if tendencia >= 0 else ""}{tendencia:.1f} %</span>'
    st.markdown(
        f"""<div class="kpi">
              <div class="kpi-etq">{escape(etiqueta)}</div>
              <div class="kpi-val">{escape(valor)}</div>
              <div class="kpi-det">{signo}{escape(detalle)}</div>
            </div>""",
        unsafe_allow_html=True,
    )


def seccion(titulo: str, subtitulo: str = "") -> None:
    sub = f"<p>{escape(subtitulo)}</p>" if subtitulo else ""
    st.markdown(f'<div class="sec"><h3>{escape(titulo)}</h3>{sub}</div>', unsafe_allow_html=True)


def aviso_demo() -> None:
    st.markdown(
        """<div class="aviso">
             <strong>Datos de demostración.</strong> Las cifras que se muestran son sintéticas y
             sirven solo para construir y probar la plataforma. Se reemplazarán por el conjunto
             curado a partir de fuentes oficiales.
           </div>""",
        unsafe_allow_html=True,
    )


def estado_vacio(titulo: str, mensaje: str) -> None:
    st.markdown(
        f"""<div class="vacio"><h4>{escape(titulo)}</h4><p>{escape(mensaje)}</p></div>""",
        unsafe_allow_html=True,
    )


def pie_pagina() -> None:
    st.markdown(
        """<div class="pie">
             Unidades Tecnológicas de Santander · Grupo de Investigación en Ingeniería del Software (GRIIS)<br>
             Datos publicados conforme a la Ley 1712 de 2014 y la Resolución MinTIC 1519 de 2020.
           </div>""",
        unsafe_allow_html=True,
    )


def pesos(valor: float, decimales: int = 1) -> str:
    """Formato compacto en pesos colombianos: $ 312,4 mil M / $ 845 M."""
    if valor is None:
        return "—"
    if abs(valor) >= 1e9:
        texto = f"{valor / 1e9:,.{decimales}f} mil M"
    elif abs(valor) >= 1e6:
        texto = f"{valor / 1e6:,.0f} M"
    else:
        texto = f"{valor:,.0f}"
    return "$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")
