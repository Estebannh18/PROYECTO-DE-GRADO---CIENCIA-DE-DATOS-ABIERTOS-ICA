"""Rutas y parámetros globales del proyecto."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ / ".env")

DIR_DATOS = RAIZ / "data"
DIR_RAW = DIR_DATOS / "raw"
DIR_INTERIM = DIR_DATOS / "interim"
DIR_PROCESSED = DIR_DATOS / "processed"
DIR_DEMO = DIR_DATOS / "demo"
DIR_EXTERNAL = DIR_DATOS / "external"
DIR_MATRICES = DIR_RAW / "matrices"

DIR_ACUERDOS = DIR_RAW / "acuerdos"
DIR_REPORTES = RAIZ / "reports"
DIR_METRICAS = DIR_REPORTES / "metricas"

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
SEMILLA = 42


def groq_api_key() -> str | None:
    """Devuelve la clave de Groq desde el entorno o desde los secretos de Streamlit."""
    clave = os.getenv("GROQ_API_KEY")
    if clave:
        return clave
    try:
        import streamlit as st

        return st.secrets.get("GROQ_API_KEY")
    except Exception:
        return None
